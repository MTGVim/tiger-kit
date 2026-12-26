"""ComfyUI 확장: 생성이 한동안 없으면 모델과 캐시를 메모리에서 내린다.

ComfyUI의 custom_nodes 폴더에 이 파일만 복사하고 서버를 다시 시작한다.
기다리는 시간은 환경 변수 COMFYUI_IDLE_UNLOAD_MINUTES로 바꾼다(기본 10분, 0이면 끔).
"""
# 로그는 서버의 문자 인코딩과 관계없이 남도록 영어로 쓴다.
import logging
import os
import threading
import time

# ComfyUI가 노드 없는 확장을 불러오기 실패로 표시하지 않게 한다.
NODE_CLASS_MAPPINGS = {}

DEFAULT_MINUTES = 10.0
POLL_SECONDS = 15.0


class IdleWatch:
    """마지막 작업 뒤 limit초가 지나면 True를 한 번만 돌려준다."""

    def __init__(self, limit):
        self.limit = limit
        self.state = (0, 0)  # 시작된 작업 수와 남은 작업 수. 확인 사이에 끝난 짧은 작업도 알아챈다.
        self.since = None  # None이면 내릴 모델이 없다.

    def due(self, now, started, remaining):
        state = (started, remaining)
        if remaining or state != self.state:
            self.state = state
            self.since = now
        elif self.since is not None and now - self.since >= self.limit:
            self.since = None
            return True
        return False


def read_minutes():
    raw = os.environ.get("COMFYUI_IDLE_UNLOAD_MINUTES", "")
    try:
        minutes = float(raw) if raw else DEFAULT_MINUTES
        if 0 <= minutes < float("inf"):
            return minutes
    except ValueError:
        pass
    logging.warning("[idle-unload] invalid COMFYUI_IDLE_UNLOAD_MINUTES %r, using %g", raw, DEFAULT_MINUTES)
    return DEFAULT_MINUTES


def run(queue, minutes):
    watch = IdleWatch(minutes * 60)
    while True:
        time.sleep(min(POLL_SECONDS, minutes * 60))
        try:
            if watch.due(time.monotonic(), queue.task_counter, queue.get_tasks_remaining()):
                # POST /free와 같은 신호다. 실행 스레드가 작업 사이에만 처리하므로 생성 중에는 내리지 않는다.
                queue.set_flag("unload_models", True)
                queue.set_flag("free_memory", True)
                logging.info("[idle-unload] idle for %g min, unloading models", minutes)
        except Exception:
            logging.exception("[idle-unload] stopped: ComfyUI internals changed")
            return


def start():
    from server import PromptServer

    minutes = read_minutes()
    if minutes:
        threading.Thread(target=run, args=(PromptServer.instance.prompt_queue, minutes), daemon=True, name="idle-unload").start()
        logging.info("[idle-unload] models unload after %g min idle", minutes)


start()
