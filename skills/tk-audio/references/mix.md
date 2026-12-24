# 음원 측정과 믹스

음악이나 효과음을 장면에 맞추려고 재거나, 낭독·음악·효과음을 한 파일로 섞거나, 여러 사람의 대사를 이을 때 읽습니다. 합성과 생성은 [tiger-audio 준비와 실행](tiger-audio.md)을 따릅니다. 예시의 파일과 폴더는 실행 소유의 새 절대 경로로 바꿉니다.

<a id="measure"></a>
## 측정

음악이나 효과음의 크기 흐름, 무음, 박자를 장면에 맞출 때는 분석 코드를 새로 쓰는 대신 [측정 도우미](../scripts/measure_audio.py)로 후보 파일을 한 번에 잽니다. FFmpeg가 읽는 음원과 영상 파일을 여러 개 받습니다.

```bash
python3 /absolute/installed-skills/tk-audio/scripts/measure_audio.py /absolute/music.wav --bpm 120
```

길이, 통합 음량, 최대 피크, 0.5초 구간별 크기(모든 채널의 평균, `--step`으로 간격 변경), 무음 구간, 갑자기 커지는 시각을 출력합니다. 생성한 음악은 요청한 길이보다 일찍 끝나고 뒤가 무음일 수 있으므로 `끝까지` 표시된 무음과 그 앞의 작아지는 구간을 확인해 쓸 길이를 정합니다. `--bpm`에 생성할 때 지정한 값을 주면 그 값의 ±2% 안에서 찾은 빠르기와 첫 박 후보 두 개도 나옵니다. 빠르기를 모르는 음원의 박자는 듣고 정합니다. 괄호 안의 배수가 클수록 그 간격에서 소리가 또렷하게 커집니다. 두 후보가 반 박자 차이로 비슷하면 어느 쪽이 정박인지는 듣고 정합니다. `--json`은 같은 값을 JSON으로 출력합니다. 손상된 부분이 있는 파일은 읽은 만큼의 값과 오류를 함께 내고 종료 코드 1로 끝납니다.

<a id="mix"></a>
## 믹스

낭독, 음악과 효과음을 한 파일로 섞을 때는 믹서를 새로 쓰는 대신 시간표를 적어 [믹스 도우미](../scripts/mix_audio.py)를 실행합니다. 경로는 시간표 파일 기준이고 시각은 영상 시작 기준 초입니다. 낭독, 음악, 효과음은 필요한 것만 적습니다.

```json
{"duration_s": 40, "lufs": -14, "voice": {"path": "narration.wav"},
 "music": {"path": "music.wav", "gain_db": -10, "duck_db": 8, "fade_out_s": 1.5},
 "effects": [{"path": "impact.wav", "hit_s": 12.5, "gain_db": -6}, {"path": "whoosh.wav", "start_s": 20, "pan": -0.4}]}
```

```bash
python3 -B /absolute/installed-skills/tk-audio/scripts/mix_audio.py mix.json --out /absolute/mix.wav
```

- 낭독 파일은 0초부터 놓이고 음악은 한 번만 재생됩니다. `duck_db`는 말하는 동안 음악을 낮추는 크기입니다.
- `hit_s`는 효과음에서 가장 큰 순간을 그 시각에 맞추고, `start_s`는 파일의 시작을 맞춥니다.
- `lufs`를 빼면 전체 음량은 그대로 두고 최대 피크만 제한합니다. 나머지 필드와 기본값은 `--help`에 있습니다.
- 결과 JSON에서 `voice_over_music_db`(말하는 동안 낭독이 음악보다 큰 정도), `over_mix_db`(효과음이 그 순간을 가운데 둔 0.5초 동안의 낭독과 음악보다 큰 정도. 그 구간이 무음이면 `null`), `music_ends_s`를 읽고 `gain_db`를 고칩니다. `limited_db`가 0보다 크면 피크를 그만큼 눌렀다는 뜻이며, 그 순간의 낭독도 함께 작아집니다. 값이 크면 겹치는 큰 효과음의 `gain_db`나 `lufs`를 낮춥니다.
- 여러 사람의 대사만 이어 한 파일로 만들 때는 음량을 맞춘 문장을 `effects`에 `start_s`와 함께 적습니다. 음악도 넣으려면 이렇게 만든 WAV를 `voice`로 지정해 한 번 더 섞어야 말하는 동안 음악이 작아집니다. 영상에 넣을 대사는 [배치 도우미](../../tk-video/references/motion/cinetic.md#음성과-장면의-시간표)로 장면에 맞춥니다.
- 다시 섞을 때는 새 파일 이름을 씁니다. 균형은 직접 들어 본 경우에만 확인했다고 보고합니다.
