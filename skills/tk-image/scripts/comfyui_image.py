#!/usr/bin/env python3
"""등록된 ComfyUI 서버(로컬·원격)로 이미지를 만든다. 사용법: references/comfyui-api.md, HTTP 절차: references/comfyui-http.md

종료 코드: 0 성공, 1 실패, 2 입력·설정 오류,
3 쓸 수 있는 서버가 없음(제출 전), 4 작업 상태를 알 수 없음(다시 제출하지 않음).
"""
import argparse
import http.client
import ipaddress
import json
import os
import signal
import socket
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zlib
from pathlib import Path

BUILTIN = Path(__file__).resolve().parent.parent / "comfyui-models"
MIN_COMFYUI = "0.26.0"
MAX_IMAGE = 64 * 1024 * 1024


class Fail(Exception):
    def __init__(self, message, code=1, settled=False):
        super().__init__(message)
        self.code = code
        self.settled = settled  # 서버에 취소할 작업이 없거나 취소를 보낼 수 없다.


class Unreachable(Exception):
    """응답을 받지 못했다. 요청이 처리됐는지는 알 수 없다."""


class Rejected(Exception):
    """서버가 오류로 응답했다."""

    def __init__(self, status, body):
        super().__init__(f"HTTP {status}")
        self.status, self.body = status, body


def note(text):
    print(text, file=sys.stderr, flush=True)


# --- 설정 -------------------------------------------------------------------

def config_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "tigerkit"


def load_config():
    path = config_dir() / "comfyui.json"
    if not path.exists():
        return {"servers": []}
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
        names = [s["name"] for s in config["servers"]]
        if len(names) != len(set(names)):
            raise ValueError("서버 이름이 겹칩니다")
        for server in config["servers"]:
            check_url(server["url"])
    except (ValueError, KeyError, TypeError) as error:
        raise Fail(f"설정을 읽을 수 없습니다: {path}: {error}", 2)
    return config


def save_config(config):
    path = config_dir() / "comfyui.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_suffix(".tmp")
    staged.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    staged.chmod(0o600)
    staged.replace(path)


def check_url(url):
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password
            or parts.path not in ("", "/") or parts.query or parts.fragment):
        raise Fail(f"주소는 http://<주소>:<포트> 형식으로 적습니다: {url}", 2)
    return f"{parts.scheme}://{parts.netloc}"


def require_private(url):
    """공개 인터넷 주소를 거절한다. 이름을 못 찾으면 접속 불가로 본다."""
    parts = urllib.parse.urlsplit(url)
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        found = {info[4][0].split("%")[0] for info in socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)}
    except OSError as error:
        raise Unreachable(f"주소를 찾을 수 없습니다: {error}")
    shared = ipaddress.ip_network("100.64.0.0/10")  # Tailscale 등이 쓰는 비공개 대역
    for text in found:
        address = ipaddress.ip_address(text)
        if not (address.is_private or address.is_loopback or (address.version == 4 and address in shared)):
            raise Fail("인터넷에 공개된 주소는 쓰지 않습니다. 사설 네트워크, VPN이나 SSH 터널의 주소를 등록하세요.", 2)


# --- 모델 -------------------------------------------------------------------

def load_models():
    models = {}
    for folder in (BUILTIN, config_dir() / "comfyui-models"):
        for path in sorted(folder.glob("*.json")):
            try:
                model = json.loads(path.read_text(encoding="utf-8"))
                graph = model["workflow"]
                for key in ("prompt", "seed", "width", "height"):
                    node, name = model["inputs"][key]
                    graph[node]["inputs"][name]
                graph[model["output"]]
                model["size"]["max"], model["timeout_seconds"], model["files"]
            except (ValueError, KeyError, TypeError) as error:
                raise Fail(f"모델 설명 파일이 잘못됐습니다: {path}: {error!r}", 2)
            if model["id"] in models:
                raise Fail(f"모델 ID가 겹칩니다: {model['id']}: {path}", 2)
            models[model["id"]] = model
    return models


def version(text):
    return tuple(int(part) for part in text.lstrip("v").split(".")[:3])


# --- HTTP -------------------------------------------------------------------

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


def call(server, path, body=None, timeout=30, raw=False):
    require_private(server["url"])
    request = urllib.request.Request(
        check_url(server["url"]) + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with OPENER.open(request, timeout=timeout) as response:
            data = response.read(MAX_IMAGE + 1)
    except urllib.error.HTTPError as error:
        text = error.read(20000).decode("utf-8", "replace")
        try:
            raise Rejected(error.code, json.loads(text))
        except ValueError:
            raise Rejected(error.code, text[:500])
    except (OSError, http.client.HTTPException) as error:
        raise Unreachable(str(getattr(error, "reason", error)))
    if raw:
        return data
    try:
        return json.loads(data) if data else None
    except ValueError:
        raise Rejected(200, "JSON이 아닌 응답")


# --- 점검 -------------------------------------------------------------------

def server_status(server):
    try:
        stats = call(server, "/system_stats", timeout=3)
        system, device = stats["system"], stats["devices"][0]
    except Unreachable as error:
        return {"name": server["name"], "reachable": False, "reason": str(error)}
    except (Rejected, KeyError, IndexError, TypeError):
        return {"name": server["name"], "reachable": False, "reason": "ComfyUI의 응답이 아닙니다"}
    gib = 1024 ** 3
    return {"name": server["name"], "reachable": True, "comfyui": system["comfyui_version"], "os": system["os"],
            "device": device["type"], "ram_free_gb": round(system["ram_free"] / gib, 1),
            "vram_total_gb": round(device["vram_total"] / gib, 1), "vram_free_gb": round(device["vram_free"] / gib, 1)}


def missing(server, status, model):
    """이 서버에서 모델을 쓰는 데 빠진 것. 빈 목록이면 쓸 수 있다."""
    need = max(MIN_COMFYUI, model.get("min_comfyui", MIN_COMFYUI), key=version)
    if version(status["comfyui"]) < version(need):
        return [f"ComfyUI {need} 이상 (지금 {status['comfyui']})"]
    problems = []
    for node in model["workflow"].values():
        kind = node["class_type"]
        info = call(server, "/object_info/" + urllib.parse.quote(kind, safe="")).get(kind)
        if not info:
            problems.append(f"노드 {kind}")
            continue
        fields = {**info["input"].get("required", {}), **info["input"].get("optional", {})}
        for name, value in node["inputs"].items():
            choices = fields.get(name, [None])[0]
            if choices == "COMBO":
                choices = fields[name][1].get("options")
            if isinstance(choices, list) and value not in choices:
                problems.append(f"{kind}.{name}={value}")
    return problems


def list_models(config, models, only=None):
    servers = []
    for server in config["servers"]:
        if only and server["name"] != only:
            continue
        status = server_status(server)
        if status["reachable"]:
            status["models"] = {}
            for model in models.values():
                try:
                    problems = missing(server, status, model)
                except (Unreachable, Rejected) as error:
                    problems = [f"점검 실패: {error}"]
                status["models"][model["id"]] = {"available": not problems, "missing": problems}
        servers.append(status)
    catalog = [{
        "id": m["id"], "name": m["name"], "use": m.get("use"), "license": m.get("license"),
        "options": {"prompt": {"required": True}, "seed": {"default": 42, "minimum": 0},
                    "width": m["size"], "height": m["size"]},
        "available_on": [s["name"] for s in servers if s.get("models", {}).get(m["id"], {}).get("available")],
        "files": m["files"]} for m in models.values()]
    return {"default_model": config.get("default_model"), "servers": servers, "models": catalog}


def choose_server(config, model, only=None):
    reasons = []
    for server in config["servers"]:
        if only and server["name"] != only:
            continue
        status = server_status(server)
        if status["reachable"]:
            try:
                problems = missing(server, status, model)
            except (Unreachable, Rejected) as error:
                problems = [str(error)]
            if not problems:
                for reason in reasons:
                    note(f"fallback: {reason}")
                return server
            reasons.append(f"{server['name']}: {', '.join(problems)}")
        else:
            reasons.append(f"{server['name']}: 접속 불가 ({status['reason']})")
    raise Fail("쓸 수 있는 ComfyUI 서버가 없습니다. " + "; ".join(reasons)
               + ". 서버 상태와 모델 파일을 확인하세요. 연결 설정은 /tk-image setup에서 바꿀 수 있습니다.", 3)


# --- 생성 -------------------------------------------------------------------

def queued(server, job):
    queue = call(server, "/queue")
    return any(item[1] == job for items in (queue["queue_running"], queue["queue_pending"]) for item in items)


def cancel(server, job):
    """이번 작업만 취소하고 대기열에서 빠졌는지 확인한다."""
    deadline = time.monotonic() + 60
    try:
        call(server, f"/api/jobs/{job}/cancel", {})
        while time.monotonic() < deadline:
            if not queued(server, job):
                return True
            time.sleep(1)
    except (Unreachable, Rejected):
        pass
    return False


def submit(server, graph, job):
    try:
        answer = call(server, "/prompt", {"prompt": graph, "prompt_id": job})
    except Rejected as error:
        if error.status == 400:
            raise Fail(f"{server['name']}에서 요청을 거절했습니다: {json.dumps(error.body, ensure_ascii=False)[:1500]}", settled=True)
        answer = None
    except Unreachable:
        answer = None
    if answer is None:  # 접수 여부를 모른다. 다시 보내지 않고 조회만 한다.
        for _ in range(10):
            time.sleep(1)
            try:
                call(server, f"/api/jobs/{job}", timeout=3)
                return
            except (Unreachable, Rejected):
                continue
        raise Fail(f"{server['name']}에 작업이 접수됐는지 알 수 없습니다. 작업 ID: {job}", 4, settled=True)
    if answer.get("prompt_id") != job or answer.get("node_errors"):
        stopped = cancel(server, answer.get("prompt_id") or job)
        result = "취소했습니다" if stopped else f"취소하려 했지만 확인하지 못했습니다. 작업 ID: {answer.get('prompt_id') or job}"
        raise Fail(f"워크플로 일부가 거절돼 {result}: {answer.get('node_errors')}", 1 if stopped else 4, settled=True)


def wait(server, job, limit):
    started = lost = gone = None
    while True:
        now = time.monotonic()
        try:
            entry = call(server, f"/history/{job}").get(job)
            if entry:
                return entry, now - (started or now)
            status = call(server, f"/api/jobs/{job}").get("status")  # 시작한 뒤에도 물어야 사라진 작업을 안다.
            if started is None and status == "in_progress":
                started = now
            lost = gone = None
        except (Unreachable, Rejected) as error:
            if getattr(error, "status", None) == 404:
                gone, lost = gone or now, None  # 대기열에서 기록으로 넘어가는 사이일 수 있어 잠시 기다린다.
                if now - gone > 30:
                    raise Fail(f"{server['name']}에서 작업을 찾을 수 없습니다({error}). 서버가 다시 시작됐을 수 있습니다.", settled=True)
            else:  # 5xx 등은 작업이 없다는 뜻이 아니다.
                lost, gone = lost or now, None
                if now - lost > 60:
                    raise Fail(f"{server['name']}에서 작업 상태를 확인하지 못했습니다({error}). 작업 ID: {job}", 4, settled=True)
        if started and now - started > limit:
            raise Fail(f"{limit}초 안에 끝나지 않았습니다.")
        time.sleep(1)


def clean_png(data, width, height):
    """PNG를 검증하고 프롬프트가 든 텍스트 청크를 뺀다."""
    if len(data) > MAX_IMAGE or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Fail("결과가 PNG가 아닙니다.")
    kept, pixels, position, size, ended = [data[:8]], zlib.decompressobj(), 8, None, False
    count = 0
    while position + 12 <= len(data):
        length, kind = struct.unpack(">I4s", data[position:position + 8])
        body = data[position + 8:position + 8 + length]
        if zlib.crc32(kind + body) != struct.unpack(">I", data[position + 8 + length:position + 12 + length].ljust(4, b"\0"))[0]:
            raise Fail("결과 PNG가 손상됐습니다.")
        if kind == b"IHDR":
            size = struct.unpack(">II", body[:8])
            channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[body[9]]
            expected = size[1] * (1 + (size[0] * channels * body[8] + 7) // 8)
        elif kind == b"IDAT":
            try:
                count += len(pixels.decompress(body))
            except zlib.error:
                raise Fail("결과 PNG가 손상됐습니다.")
        if kind not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
            kept.append(data[position:position + 12 + length])
        position += 12 + length
        ended = kind == b"IEND"
    if size != (width, height) or not ended or count != expected:
        raise Fail(f"결과 크기나 픽셀이 요청과 다릅니다: {size}")
    return b"".join(kept)


def generate(server, model, prompt, seed, width, height, output):
    graph = json.loads(json.dumps(model["workflow"]))
    for key, value in (("prompt", prompt), ("seed", seed), ("width", width), ("height", height)):
        node, name = model["inputs"][key]
        graph[node]["inputs"][name] = value
    job = str(uuid.uuid4())
    note(f"submitting: {server['name']} {model['id']} {job}")
    finished = False
    try:
        submit(server, graph, job)
        entry, seconds = wait(server, job, model["timeout_seconds"])
        finished = True
        status = entry["status"]
        if status["status_str"] != "success" or not status["completed"]:
            detail = next((m[1].get("exception_message") for m in status["messages"] if m[0] == "execution_error"), "중단됨")
            raise Fail(f"생성에 실패했습니다: {detail}")
        images = entry["outputs"].get(model["output"], {}).get("images", [])
        if len(images) != 1:
            raise Fail("지정한 출력 노드에 그림이 하나가 아닙니다.")
        query = urllib.parse.urlencode({k: images[0][k] for k in ("filename", "subfolder", "type")})
        data = clean_png(call(server, "/view?" + query, raw=True), width, height)
        with open(output, "xb") as file:
            file.write(data)
        try:
            call(server, "/history", {"delete": [job]})
        except (Unreachable, Rejected):
            note("서버에 이번 작업의 기록이 남았습니다.")
    except BaseException as error:
        if not finished and not getattr(error, "settled", False) and not cancel(server, job):
            raise Fail(f"{error or '중단했습니다.'} 취소를 확인하지 못해 서버에 작업이 남았을 수 있습니다. 작업 ID: {job}", 4)
        raise
    return {"output": str(output), "server": server["name"], "model": model["id"], "seed": seed,
            "width": width, "height": height, "job": job, "seconds": round(seconds, 1)}


def read_jobs(args, model):
    default = model["size"]["default"]
    if args.jobs:
        base = Path(args.jobs).resolve().parent
        try:
            items = json.loads(Path(args.jobs).read_text(encoding="utf-8"))
            rows = [(i["prompt"], base / i["output"], i.get("seed", args.seed), i.get("width", args.width or default),
                     i.get("height", args.height or default)) for i in items]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise Fail(f"작업 파일을 읽을 수 없습니다: {error!r}", 2)
    elif args.prompt_file and args.output:
        try:
            prompt = Path(args.prompt_file).read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise Fail(f"프롬프트 파일을 읽을 수 없습니다: {error}", 2)
        rows = [(prompt, Path(args.output).resolve(), args.seed, args.width or default, args.height or default)]
    else:
        raise Fail("--prompt-file과 --output, 또는 --jobs가 필요합니다.", 2)
    size = model["size"]
    for prompt, output, seed, width, height in rows:
        if not isinstance(prompt, str) or not prompt.strip():
            raise Fail(f"프롬프트가 비었습니다: {output}", 2)
        if type(seed) is not int or not 0 <= seed < 2 ** 63:
            raise Fail(f"시드는 0 이상의 정수입니다: {seed}", 2)
        for side in (width, height):
            if type(side) is not int or not size["min"] <= side <= size["max"] or side % size["multiple_of"]:
                raise Fail(f"크기는 {size['min']}~{size['max']}에서 {size['multiple_of']}의 배수입니다: {width}x{height}", 2)
        if output.suffix.lower() != ".png" or not output.parent.is_dir():
            raise Fail(f"출력은 이미 있는 폴더의 PNG 경로입니다: {output}", 2)
    outputs = [row[1] for row in rows]
    if len(outputs) != len(set(outputs)):
        raise Fail("출력 경로가 겹칩니다.", 2)
    if not args.jobs and outputs[0].exists():
        raise Fail(f"출력 파일이 이미 있습니다: {outputs[0]}", 2)
    return rows


def run_generate(args, config, models):
    if not config["servers"]:
        raise Fail("등록된 ComfyUI 서버가 없습니다. /tk-image setup으로 첫 서버를 연결하세요.", 3)
    name = args.model or config.get("default_model")
    if not name:
        raise Fail("--model을 지정하거나 기본 모델을 설정하세요.", 2)
    if name not in models:
        raise Fail(f"모르는 모델입니다: {name}. 가능한 값: {', '.join(models)}", 2)
    model = models[name]
    server = None
    for prompt, output, seed, width, height in read_jobs(args, model):
        if output.exists():
            note(f"skip: {output}")
            continue
        # 장마다 다시 고른다. 원격이 중간에 꺼지면 다음 장부터 다른 서버를 쓴다.
        server = choose_server(config, model, args.server)
        print(json.dumps(generate(server, model, prompt, seed, width, height, output), ensure_ascii=False), flush=True)
    if args.unload and server:
        queue = call(server, "/queue")
        if not queue["queue_running"] and not queue["queue_pending"]:
            call(server, "/free", {"unload_models": True, "free_memory": True})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    models_cmd = commands.add_parser("models", help="서버 상태, 쓸 수 있는 모델과 옵션을 JSON으로 출력")
    models_cmd.add_argument("--server")
    add = commands.add_parser("add-server", help="서버를 등록하거나 주소를 바꿈")
    add.add_argument("--name", required=True)
    add.add_argument("--url", required=True)
    add.add_argument("--first", action="store_true", help="가장 먼저 시도")
    remove = commands.add_parser("remove-server")
    remove.add_argument("--name", required=True)
    default = commands.add_parser("set-default")
    default.add_argument("--model", required=True)
    make = commands.add_parser("generate")
    for option in ("--model", "--server", "--prompt-file", "--output", "--jobs"):
        make.add_argument(option)
    make.add_argument("--seed", type=int, default=42)
    make.add_argument("--width", type=int)
    make.add_argument("--height", type=int)
    make.add_argument("--unload", action="store_true", help="끝난 뒤 대기열이 비었으면 모델을 메모리에서 내림")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        config, models = load_config(), load_models()
        if getattr(args, "server", None) and args.server not in [s["name"] for s in config["servers"]]:
            raise Fail(f"등록되지 않은 서버입니다: {args.server}", 2)
        if args.command == "models":
            print(json.dumps(list_models(config, models, args.server), ensure_ascii=False, indent=2))
        elif args.command == "add-server":
            url = check_url(args.url)
            try:
                require_private(url)
            except Unreachable as error:
                raise Fail(str(error), 2)
            servers = config["servers"]
            existing = next((s for s in servers if s["name"] == args.name), None)
            entry = {"name": args.name, "url": url}
            if existing and not args.first:
                servers[servers.index(existing)] = entry
            else:
                if existing:
                    servers.remove(existing)
                servers.insert(0 if args.first else len(servers), entry)
            save_config(config)
        elif args.command == "remove-server":
            config["servers"] = [s for s in config["servers"] if s["name"] != args.name]
            save_config(config)
        elif args.command == "set-default":
            if args.model not in models:
                raise Fail(f"모르는 모델입니다: {args.model}. 가능한 값: {', '.join(models)}", 2)
            config["default_model"] = args.model
            save_config(config)
        else:
            run_generate(args, config, models)
    except Fail as error:
        note(f"error: {error}")
        return error.code
    except (Unreachable, Rejected) as error:
        note(f"error: {error}")
        return 1
    except KeyboardInterrupt:
        note("중단했습니다.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
