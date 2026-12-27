#!/usr/bin/env bash
# TigerKit and workstation updates. Run from a terminal or the tk-update skill.
set -u

full=false
force=false
dry_run=false
for arg in "$@"; do
    case "$arg" in
        --full) full=true ;;
        -f|--force) force=true ;;
        --dry-run) dry_run=true ;;
        --pretty) ;; # Previous aliases may still pass this display flag.
        -h|--help)
            printf '%s\n' '사용법: tk-update [-f|--force] [--full] [--dry-run]' \
                '  기본: TigerKit, 공통 사용자 지침, 설치된 픽셀 도구와 uv로 설치한 tiger-audio 갱신' \
                '  --full: 타사 전역 스킬과 패키지 관리자도 갱신하고 사용자 sync.d 스크립트 실행'
            exit 0 ;;
        *) printf '알 수 없는 옵션: %s\n' "$arg" >&2; exit 2 ;;
    esac
done

accent=''
success=''
warning=''
error=''
reset=''
if [[ -t 1 && -t 2 && ${TERM:-dumb} != dumb && -z ${NO_COLOR:-} ]]; then
    accent=$'\e[1;36m'
    success=$'\e[32m'
    warning=$'\e[33m'
    error=$'\e[31m'
    reset=$'\e[0m'
fi

mode='기본 갱신'
if "$full"; then mode='전체 갱신'; fi
if "$force"; then mode+=' / TigerKit 재설치'; fi
if "$dry_run"; then mode+=' / 미리보기'; fi
printf '%s🐯 TigerKit%s  │  %s\n' "$accent" "$reset" "$mode"

failed=()
run_step() {
    local label=$1 status
    shift
    printf '\n%s▸ %s%s' "$accent" "$label" "$reset"
    if "$dry_run"; then
        printf '\n  실행 예정'
        printf ' %q' "$@"
        printf '\n'
        return
    fi
    printf '  진행 중…\n'
    if "$@"; then
        printf '  %s✓ 완료%s\n' "$success" "$reset"
    else
        status=$?
        failed+=("$label ($status)")
        printf '  %s✗ 실패%s  %s (종료 코드 %d)\n' "$error" "$reset" "$label" "$status" >&2
        return "$status"
    fi
}

skip_step() {
    printf '\n%s↷ 건너뜀%s  %s\n' "$warning" "$reset" "$1"
}

# Only steps that actually run count as covered.
covered=''
run_full_step() {
    covered+="${covered:+|}$1"
    shift
    run_step "$@"
}

overlaps_full_step() {
    [[ -n "$covered" ]] || return 1
    # ponytail: literal command match outside comment lines; a command held in a variable is missed.
    grep -av '^[[:space:]]*#' "$1" | grep -aqE "(^|[^[:alnum:]_-])($covered)"
}

update_brew() {
    brew update && brew upgrade --no-ask
}

update_tigerkit() {
    local -a install_status
    local before
    before=$(node "$skills_script" --snapshot-tigerkit 2>/dev/null) || before=''
    {
        "${tigerkit_install[@]}" 2>&1 1>&3 |
            python3 -Bu "$script_dir/compact_skills_audit.py" >&2
        install_status=("${PIPESTATUS[@]}")
    } 3>&1
    if (( install_status[0] != 0 )); then return "${install_status[0]}"; fi
    if (( install_status[1] != 0 )); then return "${install_status[1]}"; fi
    if [[ -n "$revision" ]]; then
        mkdir -p "${stamp%/*}" && printf '%s\n' "$revision" > "$stamp" || \
            printf '  다음 실행을 위한 리비전 기록을 저장하지 못했습니다.\n' >&2
    fi
    if [[ -z "$before" ]] || ! node "$skills_script" --summarize-tigerkit 2>/dev/null <<< "$before"; then
        printf '  설치 장부에서 추가·변경된 스킬을 확인하지 못했습니다.\n'
    fi
}

# 외부 도구의 새 버전은 알리기만 하고 갱신 결과를 바꾸지 않는다.
show_backends() {
    local title="$1" script="$script_dir/../../tk-skill-vet/scripts/check_backends.py" found
    shift
    if "$dry_run" || [[ ! -f "$script" ]]; then return 0; fi
    found=$(python3 -B "$script" "$@") || :
    if [[ -n "$found" ]]; then
        printf '\n%s▸ %s%s\n  %s\n' "$accent" "$title" "$reset" "${found//$'\n'/$'\n'  }"
    fi
}

script_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
guidance_script="$script_dir/install_user_guidance.py"
skills_script="$script_dir/update-global-skills.mjs"
tigerkit_install=(npx -y skills@latest add MTGVim/tiger-kit -g -a codex claude-code hermes-agent --skill '*' -y --quiet)

stamp="${XDG_CACHE_HOME:-$HOME/.cache}/tk-sync-sha-hermes-agent"
revision=''
cached=''
if command -v git >/dev/null 2>&1; then
    if ! "$dry_run"; then printf '  최신 버전 확인 중…\n'; fi
    remote=$(git ls-remote https://github.com/MTGVim/tiger-kit refs/heads/main 2>/dev/null)
    revision=${remote%%[[:space:]]*}
fi
if [[ -f "$stamp" ]]; then
    IFS= read -r cached < "$stamp" || :
fi
tigerkit_ready=false
if command -v npx >/dev/null 2>&1; then
    if [[ -n "$revision" && "$revision" == "$cached" ]] && ! "$force"; then
        skip_step "TigerKit 최신 버전 (${revision:0:12})"
        tigerkit_ready=true
    elif "$dry_run"; then
        run_step 'TigerKit 스킬' "${tigerkit_install[@]}"
        tigerkit_ready=true
    elif run_step 'TigerKit 스킬' update_tigerkit; then
        tigerkit_ready=true
    fi
else
    failed+=('스킬 갱신 (npx 미설치)')
fi
if "$tigerkit_ready"; then
    if "$dry_run"; then
        printf '\n%s▸ 공통 사용자 지침 미리보기%s\n' "$accent" "$reset"
        printf '  현재 설치본과 호스트 디렉터리를 기준으로 표시합니다.\n'
        if ! python3 -B "$guidance_script" --check --compact; then
            failed+=('공통 사용자 지침 미리보기')
        fi
    else
        run_step '공통 사용자 지침 등록 및 갱신' python3 -B "$guidance_script" --apply --compact
    fi
else
    skip_step 'TigerKit 갱신 후 공통 사용자 지침을 다시 갱신하세요.'
fi

audio_retirement_deferred=false
if ! "$tigerkit_ready"; then audio_retirement_deferred=true; fi
if command -v uv >/dev/null 2>&1; then
    if audio_tools=$(uv tool list); then
        audio_installed=false
        while read -r package _; do
            if [[ "$package" == tiger-audio ]]; then
                audio_installed=true
                break
            fi
        done <<< "$audio_tools"
        if "$audio_installed"; then
            run_step 'tiger-audio' uv tool upgrade tiger-audio || audio_retirement_deferred=true
        elif command -v tiger-audio >/dev/null 2>&1; then
            skip_step 'tiger-audio는 설치에 사용한 도구로 갱신하세요.'
        else
            skip_step 'tiger-audio 미설치'
        fi
    else
        status=$?
        audio_retirement_deferred=true
        failed+=("tiger-audio 설치 확인 ($status)")
        printf '\n  %s✗ 실패%s  tiger-audio 설치 확인 (종료 코드 %d)\n' "$error" "$reset" "$status" >&2
    fi
elif command -v tiger-audio >/dev/null 2>&1; then
    skip_step 'tiger-audio 갱신에 사용할 uv를 찾지 못했습니다.'
else
    skip_step 'tiger-audio 미설치'
fi

if command -v npx >/dev/null 2>&1; then
    if "$full"; then
        TIGERKIT_DEFER_AUDIO_RETIREMENT="$audio_retirement_deferred" \
            TIGERKIT_UPDATE_SKILLS_SCRIPT="$skills_script" \
            run_step '전역 스킬' npx -y --package=skills -c 'node "$TIGERKIT_UPDATE_SKILLS_SCRIPT" --all'
    else
        TIGERKIT_DEFER_AUDIO_RETIREMENT="$audio_retirement_deferred" \
            TIGERKIT_UPDATE_SKILLS_SCRIPT="$skills_script" \
            run_step 'TigerKit 설치 스킬 확인' npx -y --package=skills -c 'node "$TIGERKIT_UPDATE_SKILLS_SCRIPT"'
    fi
fi

if "$full"; then
    if command -v bun >/dev/null 2>&1; then run_full_step 'bun upgrade' 'Bun' bun upgrade; fi
    if command -v brew >/dev/null 2>&1; then
        if "$dry_run"; then
            run_step 'Homebrew 목록' brew update
            run_full_step 'brew upgrade' 'Homebrew 패키지' brew upgrade --no-ask
        else
            run_full_step 'brew upgrade' 'Homebrew' update_brew
        fi
    fi
    if command -v gh >/dev/null 2>&1; then run_full_step 'gh extension upgrade --all' 'GitHub CLI 확장' gh extension upgrade --all; fi
    if command -v rustup >/dev/null 2>&1; then run_full_step 'rustup update' 'Rust' rustup update; fi
    if command -v npm >/dev/null 2>&1; then run_full_step 'npm update -g' '전역 npm 패키지' npm update -g; show_backends '다른 Node에 설치된 npm 도구' --npm-paths; fi

    extensions="$HOME/.config/tiger-kit/sync.d"
    if [[ -d "$extensions" && -O "$extensions" && ! -L "$extensions" ]]; then
        export LC_COLLATE=C
        for extension in "$extensions"/*; do
            [[ -e "$extension" || -L "$extension" ]] || continue
            if [[ -f "$extension" && -x "$extension" && -O "$extension" && ! -L "$extension" ]]; then
                label="사용자 갱신: ${extension##*/}"
                if overlaps_full_step "$extension"; then label+=' (기본 단계와 겹침)'; fi
                run_step "$label" "$extension"
            else
                skip_step "사용자 실행 파일 확인 필요: ${extension##*/}"
            fi
        done
    fi
fi

pixel="$script_dir/../../tk-pixel/scripts/pixel.py"
if "$tigerkit_ready" && [[ -f "$pixel" ]]; then
    if "$dry_run"; then
        printf '\n  설치된 픽셀 도구만 검증 후 갱신하고 외부 도구의 최신 버전을 조회합니다.\n'
    elif ! python3 -B "$pixel" update-installed; then
        failed+=('픽셀 도구 호환성 검사와 갱신')
    fi
fi
show_backends '스킬이 쓰는 외부 도구' --all
python3 -B "$script_dir/retired_items.py" || :

if (( ${#failed[@]} )); then
    printf '\n%s✗ 실패한 단계 %d개%s\n' "$error" "${#failed[@]}" "$reset" >&2
    printf '  - %s\n' "${failed[@]}" >&2
    exit 1
fi
if "$dry_run"; then
    printf '\n%s✓ 갱신 미리보기 완료%s\n' "$success" "$reset"
else
    printf '\n%s✓ 갱신 완료%s\n' "$success" "$reset"
fi
