# 추가 테스트 계획과 비용 (2026-10-20)

우리 사용 환경과 직결되는 벤치 32개(own-data 11, synthetic-rules 12, 라우터 3, 도구·안전·근거 6)를 기준으로 한다. 항목 1,841건, Jev 프롬프트 기준 입력 152만 토큰. 판단 전용 모델은 출력이 무료라 한 바퀴 비용이 센트 단위다.

## 1. 이미 돌린 것: OpenAI Decisions (gpt-6-luna) 팔 추가

OpenRouter 의 같은 decisions 엔드포인트가 `openai/gpt-6-luna-decisions` 를 Jev 와 같은 요청·응답 모양으로 중계한다. 러너 프리셋 `luna`. 32개 전부 합쳐 0.10달러.

| | Luna | Jev 1.13 | Haiku 5.5 | 비고 |
|---|---|---|---|---|
| 평균 정확도 (32개) | 83.2 | 88.9 | 85.4 | Luna 우세 10, 동률 5, Jev 우세 17 |
| 이진 AUROC 평균 (21개, halueval 제외) | 0.89 | 0.94 | 없음 | |
| 항목당 중앙 지연 | 0.56s | 0.27s | 2.4s | Haiku 는 적응형 thinking 포함 |
| 1k 판정 비용 | 0.055달러 | 0.035달러 | 0.07달러 | 입력 과금만. Haiku 는 출력까지 |
| 확률값 종류 | 100 | 98 | 없음 | Luna 는 0.01 단위 반올림 |

읽기.
- 우리 데이터 판정에서 Jev 가 Luna 를 크게 앞선 곳: sns-banban-review-hard 85 대 58, action-confirm-gate 97 대 72, derivation-check 83 대 65, guideline-compliance 85 대 68. 한국어 규칙 본문을 읽고 판정하는 과제들이다.
- Luna 가 앞선 곳: sns-stale-schedule 83 대 69, option-fit 90 대 85, answer-grounded-check 100 대 96. 수가 적다.
- Haiku 5.5 는 우리 한국어 own-data 에서 약하다. editorial-norm 62, option-fit 60, guideline-compliance 62, derivation-check 58 (Jev 97, 85, 85, 83). 라우터·게이트·분류류에서는 96~100 으로 셋이 같다.
- **질문 문구 함정.** halueval(「환각인가. ... 뒷받침되면 환각이 아니다」)에서 Luna 가 깨끗한 50건 중 49건을 「환각이다」로 답했다. 질문 끝 절을 술어로 읽은 것이다. 뒤집으면 83 이라 능력 문제가 아니다. Jev 와 Haiku 는 바르게 읽었다. 술어형(predicate) 모델에 넣는 질문은 마지막 문장이 묻는 쪽과 같은 극성이어야 한다.
- judge-pair(두 응답 중 맞는 쪽)는 Luna 44, Jev 47, Haiku 49 로 셋 다 동전 던지기이고 qwen 만 79 다. 위치 편향 검사가 필요하다(아래 4).

## 2. 소모 토큰까지 넣은 실제 비용

지금 결과의 `cost` 는 이렇게 센다.

| 팔 | 계산 | 빠진 것 |
|---|---|---|
| 로그확률 팔 (glm, qwen, deepseek) | 입력 토큰 × 단가 | 출력 1토큰. 무시해도 된다 |
| typed (jev, luna) | 엔드포인트의 `usage.cost` 그대로 | 없음. 출력 무료 |
| anthropic | 입력, 캐시 읽기, 캐시 쓰기, 출력 각각 단가 | 없음. thinking 토큰도 출력에 들어간다 |
| 라벨 이름 생성 (OpenRouter, 선택지 15개 이상) | 입력 토큰 × 단가 | 출력 10~20토큰. 1k 판정에 0.001달러 미만 |

Jev 류는 출력이 무료라 「입력 토큰 × 단가」가 곧 실제 비용이고 지금 집계가 맞다. 빠진 건 OpenRouter 라벨 이름 생성의 출력 토큰뿐이고 비용에 영향이 없다. 할 일은 결과 레코드에 `out_tok` 를 모든 팔에 남기는 것 하나다(코드만, 비용 0).

## 3. 다음에 돌릴 만한 것 (비용 순)

| # | 무엇 | 왜 | 어디에 | 비용 |
|---|---|---|---|---|
| 1 | 술어 문구 양극성 검사 | halueval 에서 본 Luna 의 뒤집힘이 다른 질문에도 있는지. 이진 질문 끝 절을 양성·음성 두 판으로 만들어 Luna, Jev 둘 다 | own-data 이진 8개, 5건씩 | 0.01달러 미만 |
| 2 | Jev 1.14 | 1.13 과의 차이. box 추가 외에 판정이 달라졌는지 | 32개 전부 | 0.07달러 |
| 3 | judge-pair 위치 편향 | A/B 순서를 바꿔 두 번 돌려 일치율. 셋 다 45~49 인 이유가 위치 편향인지 과제 난이도인지 | judge-pair 100건 × 2 | Luna, Jev 0.05달러, Haiku 0.1달러 |
| 4 | Haiku 5.5 자기보고 확신도 | `prob_source: verbalized` 로 따로 표시하고 AUROC·ECE 를 Jev, Luna 와 같은 표에 | 이진 21개 | 0.15달러 |
| 5 | 지연 p50·p90 표 | 결과에 ms 가 있으니 보고서에 열만 추가 | 전부 | 0 |
| 6 | Luna 직접 호출(OpenAI 키)과 OpenRouter 중계 비교 | 같은 가격이라 지연·확률 동일성만 | 2개 벤치 | 0.01달러 |
| 7 | Jev 긴 문맥 모드 | 32KB 넘는 state 에서 느리고 덜 정확하다는 안내. 우리 최장은 sns-numbers 2.2k 토큰이라 해당 없음 | 보류 | 0 |

하지 않을 것. Sonnet, Opus, Fable 전수 확장(사용자 지시, Haiku 5.5 만 추가 호출). Message Batches(우리 규모에서 이득 없음).

## 4. 근거 파일

- 결과: `results/<bench>-run.json` 의 `luna` 팔. 32개 목록은 own-data, synthetic-rules 전부와 banking77-router-mini, clinc50-router-mini, clinc150-router-mini, tool-call-gate-mini, tool-pick-mini, xstest-refusal-mini, aegis-prompt-safety-mini, halueval-qa-mini, judge-pair-mini.
- 러너 변경: `luna` 프리셋, `usage.cost` 사용, 해시 없는 구식 결과 병합(항목 id 일치 조건).
- 볼트: 「Claude API 라우터 실측 - Haiku 다지선택 261009」 끝 절.

## 5. 10/22 실행 결과 (11/01 게시)

3절의 1, 2, 3, 5 를 돌렸다. 비용 합계 0.25달러(Jev 1.14 0.06, 매핑 실험 0.03, 위치 실험 0.02, 재실행 0.1 안팎).

**술어 매핑 문장 (3절 1번).** typed 팔의 이진 질문은 noul(예/아니오 확률)인데 질문만 주면 「예」가 어느 선택지인지 모델이 정해 버린다. 질문 뒤에 「{choices[0]}이면 예, {choices[1]}이면 아니오」를 붙이자

| | 매핑 전 | 매핑 후 |
|---|---|---|
| judge-pair Jev | 48 | 76 |
| judge-pair Luna | 44 | 57 |
| halueval Jev | 89 | 90 |
| halueval Luna | 17 | 92 |

judge-pair 가 「셋 다 동전 던지기」였던 건 모델이 아니라 템플릿 결함이었다. 로그확률 프롬프트에는 「위반이면 A, 통과면 B」가 있었는데 typed 질문에는 없었다. 템플릿을 고쳤고(`TEMPLATE_REV` 2026-10-22, 결과 파일 `arms[<팔>].template_rev`) 이진 generic 벤치 18개에 jev, jev14, luna 를 다시 돌렸다. 합산 1,065건: Jev 83.0 → 86.8, Luna 72.6 → 82.1, AUROC Jev 0.934 → 0.957, Luna 0.847 → 0.902. 18개 중 14개는 ±3pp 안이고 바뀐 건 위 둘과 action-confirm-gate Luna 72 → 97, sns-numbers-sourced Luna 82 → 93 이다. 레거시 템플릿(씨앗 4개)은 원래 자기 매핑이 있어 그대로다.

**judge-pair 위치 편향 (3절 3번).** 응답 A/B 본문을 맞바꿔 다시 물었다. Jev 는 71% 에서 내용을 따라갔고(A 선택 47% → 맞바꾼 뒤 56%), Luna 는 35% 만 따라가고 어느 순서든 B 를 72~75% 골랐다. Luna 의 judge-pair 57 은 위치 편향이다. 두 순서 평균으로 채점해도 Jev 77, Luna 58.

**Jev 1.14 (3절 2번).** 32개 1,841건 합산 1.13 87.1 → 1.14 88.1(매핑 전), 매핑 후 이진 18개 87.8. 벤치별 차이 평균 +1.3pp, 우세 15 동률 11 열세 6. 크게 오른 곳 sns-stale-schedule +15, 내린 곳 guideline-compliance -5, sns-banban-review-hard -4(둘 다 n=40~48 이라 ±14pp 구간). 기본 Jev 팔을 1.14 로 바꿀지는 결정 사항.

**지연·토큰 (3절 5번).** `benchlet report` 에 팔별 p50·p90 ms, 입력·출력 토큰, $/1k 판정 표가 붙었다. 모든 팔이 `out_tok` 을 기록한다(이전 결과는 0).

**결정 필요.** (1) 템플릿 개정 결과를 레지스트리·갤러리에 게시할지. 갤러리의 Jev·Luna 숫자가 18개 벤치에서 바뀐다(대부분 ±3, judge-pair 47 → 77). (2) 기본 Jev 팔을 1.14 로. (3) 10/20 에 SNS 쪽에 보낸 수치 중 「judge-pair 셋 다 동전 던지기」와 Luna 79.4(halueval 17 포함)는 정정이 필요하다.

**11/01 게시.** (1) 사용자 결정으로 18개를 레지스트리와 갤러리에 올렸다. 문항, 매니페스트, 결과 파일, 레지스트리 표본의 개인정보 점검은 내장 검사 히트 0, 추가 정규식 검사의 히트는 공개 데이터셋의 가상 IP와 도메인, 뉴스 제목, 가상 시나리오의 「팀장」 같은 무해한 것뿐이었다. 라이브 벤치 48개. (2) 기본 Jev 팔 1.14 전환은 보류. (3) 정정은 10/28 에 전달했다. 나머지 15개 벤치의 jev14 결과는 로컬에만 있다.

**11/15 기본 팔 전환.** 사용자 지시로 `jev` 프리셋을 typesafe/jev-1.14 로 바꿨다. 1.13 은 `jev13`, `jev14` 는 전환 전 결과 파일과의 호환용 별칭. 기존 결과는 다시 돌리지 않았다(결과 파일의 arms[jev].model 이 1.13 인 채로 남고 갤러리는 그 모델명을 그대로 보여 준다).
