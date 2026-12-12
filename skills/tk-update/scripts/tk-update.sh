#!/usr/bin/env bash
# TigerKit and workstation updates. Run from a terminal or the tk-update skill.
set -u

full=false
force=false
dry_run=false
setup_guidance=false
guidance_approval=
for arg in "$@"; do
    case "$arg" in
        --full) full=true ;;
        -f|--force) force=true ;;
        --dry-run) dry_run=true ;;
        --setup-guidance) setup_guidance=true ;;
        --setup-guidance=*)
            setup_guidance=true
            guidance_approval=${arg#*=}
            if [[ ! "$guidance_approval" =~ ^[0-9a-f]{64}$ ]]; then
                printf '%s\n' '사용자 지침 승인 지문은 64자리 소문자 SHA-256 값이어야 합니다.' >&2
                exit 2
            fi ;;
        --pretty) ;; # Previous aliases may still pass this display flag.
        -h|--help)
            printf '%s\n' '사용법: tk-update [-f|--force] [--full] [--dry-run] | [--setup-guidance] [--dry-run]' \
                '  기본: TigerKit, 설치된 전역 스킬, 등록된 공통 사용자 지침 갱신' \
                '  --full: 설치된 패키지 관리자와 사용자 sync.d 스크립트도 실행' \
                '  --setup-guidance: 공통 사용자 지침 등록' \
                '  --setup-guidance=<승인 지문>: 확인한 등록 계획 적용'
            exit 0 ;;
        *) printf '알 수 없는 옵션: %s\n' "$arg" >&2; exit 2 ;;
    esac
done

failed=()
step=0
run_step() {
    local label=$1 status
    shift
    step=$((step + 1))
    printf '\n[%d] %s\n' "$step" "$label"
    if "$dry_run"; then
        printf '  실행 예정:'
        printf ' %q' "$@"
        printf '\n'
    elif "$@"; then
        printf '  완료: %s\n' "$label"
    else
        status=$?
        failed+=("$label ($status)")
        printf '  실패: %s (종료 코드 %d)\n' "$label" "$status" >&2
        return "$status"
    fi
}

skip_step() {
    printf '  건너뜀: %s\n' "$1"
}

update_brew() {
    brew update && brew upgrade --no-ask
}

update_tigerkit() {
    npx -y skills add MTGVim/tiger-kit -g -a codex claude-code hermes-agent --skill '*' -y || return $?
    if [[ -n "$revision" ]]; then
        mkdir -p "${stamp%/*}" && printf '%s\n' "$revision" > "$stamp" || \
            printf '  다음 실행을 위한 리비전 기록을 저장하지 못했습니다.\n' >&2
    fi
}

guidance_script="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/install_user_guidance.py"

if "$setup_guidance"; then
    if "$full" || "$force"; then
        printf '%s\n' '--setup-guidance는 --dry-run과 함께 사용할 수 있습니다.' >&2
        exit 2
    fi
    if "$dry_run"; then
        python3 -B "$guidance_script" --check || exit $?
    elif [[ -n "$guidance_approval" ]]; then
        run_step '공통 사용자 지침 등록' python3 -B "$guidance_script" --apply --expected-plan "$guidance_approval"
    else
        run_step '공통 사용자 지침 등록' python3 -B "$guidance_script" --apply
    fi
else
    stamp="${XDG_CACHE_HOME:-$HOME/.cache}/tk-sync-sha-hermes-agent"
    revision=''
    cached=''
    if command -v git >/dev/null 2>&1; then
        remote=$(git ls-remote https://github.com/MTGVim/tiger-kit refs/heads/main 2>/dev/null)
        revision=${remote%%[[:space:]]*}
    fi
    if [[ -f "$stamp" ]]; then
        IFS= read -r cached < "$stamp" || :
    fi
    tigerkit_ready=false
    if command -v npx >/dev/null 2>&1; then
        if [[ -n "$revision" && "$revision" == "$cached" ]] && ! "$force"; then
            skip_step "TigerKit 이미 ${revision:0:12}"
            tigerkit_ready=true
        elif "$dry_run"; then
            run_step 'TigerKit 스킬' npx -y skills add MTGVim/tiger-kit -g -a codex claude-code hermes-agent --skill '*' -y
            tigerkit_ready=true
        elif run_step 'TigerKit 스킬' update_tigerkit; then
            tigerkit_ready=true
        fi
        run_step '전역 스킬' npx -y skills update -g </dev/null
    else
        failed+=('TigerKit·전역 스킬 (npx 미설치)')
    fi
    if "$tigerkit_ready"; then
        run_step '공통 사용자 지침' python3 -B "$guidance_script" --managed-only --apply
    else
        skip_step 'TigerKit 갱신 후 공통 사용자 지침을 다시 갱신하세요.'
    fi
fi

if "$full"; then
    if command -v bun >/dev/null 2>&1; then run_step 'Bun' bun upgrade; fi
    if command -v brew >/dev/null 2>&1; then
        if "$dry_run"; then
            run_step 'Homebrew 목록' brew update
            run_step 'Homebrew 패키지' brew upgrade --no-ask
        else
            run_step 'Homebrew' update_brew
        fi
    fi
    if command -v gh >/dev/null 2>&1; then run_step 'GitHub CLI 확장' gh extension upgrade --all; fi
    if command -v rustup >/dev/null 2>&1; then run_step 'Rust' rustup update; fi
    if command -v npm >/dev/null 2>&1; then run_step '전역 npm 패키지' npm update -g; fi

    extensions="$HOME/.config/tiger-kit/sync.d"
    if [[ -d "$extensions" && -O "$extensions" && ! -L "$extensions" ]]; then
        export LC_COLLATE=C
        for extension in "$extensions"/*; do
            [[ -e "$extension" || -L "$extension" ]] || continue
            if [[ -f "$extension" && -x "$extension" && -O "$extension" && ! -L "$extension" ]]; then
                run_step "사용자 갱신: ${extension##*/}" "$extension"
            else
                skip_step "사용자 실행 파일 확인 필요: ${extension##*/}"
            fi
        done
    fi
fi

if (( ${#failed[@]} )); then
    printf '\n갱신 실패 항목\n' >&2
    printf '  %s\n' "${failed[@]}" >&2
    exit 1
fi
if "$dry_run"; then
    printf '\n갱신 미리보기 완료\n'
else
    printf '\n갱신 완료\n'
fi
