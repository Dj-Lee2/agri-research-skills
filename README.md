# 수확 후 관찰 자료를 읽는 연구 스킬

가상의 딸기 포장 기록을 점검하고 비교해 한국어 메모로 정리합니다. 실제 연구 결과나 포장 권고가 아닙니다. 실행 도구는 Python 3.9 이상 표준 라이브러리만 사용합니다.

## 바로 실행

이 폴더에서 다음 명령을 실행하세요.

```sh
python3 skills/statistical-qc/scripts/inspect_csv.py examples/crates.csv
python3 -B -m unittest discover -s tests -v
```

예제는 12행 중 8행을 사용합니다. 결측, 범위 초과, 중복 ID 두 행은 보류합니다. 원본은 바뀌지 않습니다. `--json`은 기계 판독용 출력, `--strict`는 보류 시 종료 코드 1을 반환하는 옵션입니다. 입력 오류는 코드 2입니다.

## 에이전트에 요청하기

`skills/` 아래 각 폴더의 `SKILL.md`를 작업 지침으로 열어 주세요. 아래 순서로 앞 단계의 출력을 다음 단계에 전달하거나 필요한 단계만 사용하세요.

1. **statistical-qc** — “`examples/crates.csv`에서 상자별 손상률(%)을 점검하고, 보류 사유와 포장별 평균을 보여 줘.” 한 시점, 상자당 한 행, `crate_id,pack,damage_pct` 형식입니다.
2. **evidence-synthesis** — “`examples/notes.md`와 점검 결과로 48시간 뒤 완충−기본 차이를 정리해 줘. 같은 자료를 두 번 세지 마.”
3. **research-writing** — “근거표에서 현장용 메모를 작성해 줘. 상반된 관찰과 확인할 사항을 포함해 줘.”

검산 기준: 가는 −4%p, 나는 +1%p입니다. 다는 중복이고 라는 비교 조건이 다릅니다. 단일 효과로 합치지 않습니다.
