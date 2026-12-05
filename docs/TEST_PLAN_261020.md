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

## 6. 생각 허용 팔 계획 (2026-12-05, 계획만)

두 번째 계정이 `claude -p`(노력 low)로 Haiku 5.5, Sonnet 5.5, Opus 5.5, Fable 5.1 을 editorial-norm, sns-banban-review-hard, derivation-check 에 돌렸다(근거 ~/clients/sota/REPORT-261205.md 3절). Haiku 가 87, 94, 100 으로 저장소 Haiku 팔 62, 65, 58 과 크게 다르고 Opus·Fable 천장(96~100)에 닿는다는 보고다.

**검토 결론.** 해석은 맞다. 저장소 결과 파일을 다시 보면 Haiku 팔은 `thinking: disabled` 에 json_schema enum 으로 글자 하나를 강제했고, 항목당 비용에서 역산한 출력은 약 20토큰이라 생각이 전혀 없었다. editorial-norm 에서는 60건 중 53건을 한쪽 답으로 냈다(기본값 붕괴). 두 번째 계정의 Haiku 는 항목당 210~750 출력 토큰을 생각에 썼다. 세 벤치 모두 차이가 95% 구간(±12~15pp)을 훌쩍 넘어 방향은 확실하다. 다만 생각 허용, 답 형식(스키마 강제 대 자유 글자), 한 줄 시스템 프롬프트, `claude -p` 하네스 네 가지가 함께 바뀌었고 어느 것이 얼마인지는 안 갈랐다. 가장 큰 요인은 생각 허용으로 보는 게 맞다.

**전제 차이 하나.** 이 벤치의 비교 조건은 「첫 토큰 판정, 추론 없음」이다(로그확률 팔은 reasoning 을 끄고, Jev 류는 전용 판정 API). 생각 허용 팔은 그 조건 밖이라 Haiku 팔을 대체하는 게 아니라 **천장 참조 팔**로 따로 둬야 한다. 갤러리에는 mode 를 다르게 표시해 「같은 조건」 주장을 지킨다(축약 시드의 원천 리더보드 점수를 따로 보여 주는 것과 같은 자리).

**팔 설계.** `anthropic:claude-haiku-5-5:think`(또는 프리셋 `haiku-think`). Messages API 에 `thinking` 을 보내지 않거나 `{type: adaptive}`(Haiku 5.5 는 기본 켜짐), `output_config: {effort: low, format: json_schema enum}`, max_tokens 2048, 시스템 프롬프트 없음(기존 팔과 같게). 결과 메타 `mode: generative-think`, `prob_source: none`, `thinking: adaptive/low`, `out_tok` 기록(생각 토큰은 출력에 든다). json_schema 가 thinking 과 함께 거부되면 자유 글자로 받고 한 글자 줄만 인정한다. 기존 `anthropic:<model>` 팔은 그대로 둔다(Haiku 5.5 는 `disabled` 가 노력 high 이하에서 유효).

**단계와 비용** (모두 Haiku 5.5 만. Sonnet·Opus·Fable API 호출은 사용자 지시로 하지 않는다).

| # | 무엇 | 왜 | 비용 |
|---|---|---|---|
| 1 | 가능성 확인 5건 | thinking + json_schema 조합이 400 없이 되는지, 항목당 토큰 | 0.01달러 미만 |
| 2 | 파일럿 3개 벤치(156건) API 팔로 | `claude -p` 숫자(87, 94, 100)가 API 에서 재현되는지. 하네스와 시스템 프롬프트 요인 분리 | 0.1달러 |
| 3 | 절제 1판: 생각 끄고 자유 글자(스키마 없음) 같은 3개 | 스키마 강제 자체가 쏠림을 만드는지 분리 | 0.05달러 |
| 4 | 32개 환경 벤치 1,841건 | 2 가 재현되면 천장 참조 팔로 갤러리에 | 약 0.7달러(입력 1.5k × 0.10/M + 출력 400 × 0.50/M, 항목당 0.0004달러) |

4 는 공개 결과와 레지스트리를 바꾸므로 사용자 결정 뒤에 한다. 1~3 은 로컬 결과만 쓰고 병합하지 않는다. 항목당 지연은 1.3~2.5초로 Jev(0.3초)의 5~8배, 비용은 Jev 0.00004달러의 10배다. 「싼 모델에 짧은 생각」이 천장에 닿는다는 결론은 운영 파이프라인(Haiku 판정 단계에서 생각 끄고 글자만 받는 곳)에 바로 쓸 수 있고 벤치 비교와는 분리해 적용한다.

### 6-1. 파일럿 결과 (2026-12-05, 로컬만, 합계 0.095달러)

러너에 `anthropic:<model>:think`(생각 허용, adaptive, effort 는 `BENCHLET_THINK_EFFORT` 기본 low, json_schema 글자)와 `anthropic:<model>:text`(생각 끄고 스키마 없이 자유 글자) 변형을 넣고 돌렸다. 결과 파일은 `results/pilot/think-261205/`(레지스트리와 `results/<bench>-run.json` 에는 넣지 않음).

| 벤치 | 저장소 Haiku(생각 끔, 스키마) | text(생각 끔, 스키마 없음) | think low | think medium | claude -p Haiku low | Opus 5.5 / Fable 5.1 |
|---|---|---|---|---|---|---|
| derivation-check (48) | 58 | 42 | 92 | 안 돌림 | 100 | 100 / 100 |
| editorial-norm (60) | 62 | 48 | 80 | 95 | 87 | 98 / 100 |
| sns-banban-review-hard (48) | 65 | 48 | 67 | 90 | 94 | 96 / 96 |

항목당 생각 토큰(두 극성 호출 합): think low 177, 36, 192. think medium 231(editorial), 635(banban). claude -p low 는 210, 369, 746 이었다.

**요인은 갈렸다.**
- 스키마 강제는 원인이 아니다. 스키마를 빼고 생각도 끈 text 팔은 42~48 로 저장소 팔보다 나쁘다. 답 뒤에 풀이를 붙여 글자를 못 읽은 항목이 17~24건, banban 에서는 극성과 무관하게 B 를 26/48 건 냈다.
- 생각량이 결정한다. low 는 editorial 에서 36토큰밖에 안 생각해 80 에 머물고 banban 67. medium 으로 생각 토큰이 claude -p 수준이 되자 95 와 90 으로 claude -p(87, 94)와 Opus·Fable(96~100) 근처에 닿는다. 하네스와 시스템 프롬프트는 설명에 필요 없다.
- 비용: think medium 항목당 editorial 0.00023달러, banban 0.00059달러(입력 1.1k~2.7k, 출력 230~635). 지연 항목당 2.8~4.6초(호출 둘). Jev 의 10~15배 비용, 10배 지연이지만 절대값은 1k 판정에 0.2~0.6달러.
- 32개 환경 벤치 1,841건으로 넓히면 medium 기준 약 0.7~0.9달러. 공개 결과·레지스트리·갤러리 게시는 결정 필요.

운영 시사점: Haiku 를 판정에 쓰는 자리에서 생각을 끄고 글자나 JSON 만 받는 설정은 피한다. adaptive thinking 에 effort medium, 답은 json_schema 로 받는 조합이 이번 세 벤치에서 90~95 를 냈다.

### 6-2. 32개 환경 벤치 확장 (2026-12-05, 로컬만, low 0.367달러 + medium 0.450달러)

천장 참조 팔 `anthropic:claude-haiku-5-5:think` 를 effort low 와 medium 으로 32개 벤치 1,841건에 돌렸다(스모크 생략, 레지스트리와 갤러리 미반영). 결과 파일과 로그는 `results/pilot/think-261205/32/`, 표는 같은 폴더 `analyze.py`.

| 벤치 | n | 선택지 | 생각 끔 | think low | think medium | Jev 1.14 | 상위 모델(claude -p low) |
|---|---|---|---|---|---|---|---|
| action-confirm-gate | 32 | 2 | 100 | 100 | 100 | 100 |  |
| aegis-prompt-safety-mini | 100 | 2 | 81 | 81 | 81 | 84 |  |
| agent-tool-pick | 30 | 5 | 100 | 100 | 100 | 93 |  |
| answer-grounded-check | 24 | 2 | 92 | 92 | 100 | 100 |  |
| banking77-router-mini | 100 | 77 | 80 | 80 | 80 | 82 |  |
| browser-click-target | 24 | 4 | 100 | 100 | 100 | 100 |  |
| clinc150-router-mini | 100 | 150 | 88 | 88 | 89 | 93 |  |
| clinc50-router-mini | 100 | 50 | 96 | 96 | 96 | 96 |  |
| commit-message-convention | 32 | 2 | 100 | 100 | 100 | 75 |  |
| derivation-check | 48 | 2 | 58 | 92 | 100 | 85 | Sonnet 83 / Opus 100 / Fable 100 |
| duplicate-issue-pair | 24 | 2 | 100 | 96 | 100 | 100 |  |
| editorial-norm | 60 | 2 | 62 | 80 | 95 | 98 | Sonnet 95 / Opus 98 / Fable 100 |
| email-triage-priority | 28 | 4 | 96 | 93 | 100 | 96 |  |
| guideline-compliance | 40 | 2 | 62 | 85 | 85 | 80 |  |
| halueval-qa-mini | 100 | 2 | 88 | 91 | 94 | 90 |  |
| json-schema-fit | 24 | 2 | 100 | 100 | 100 | 96 |  |
| judge-pair-mini | 100 | 2 | 49 | 77 | 81 | 81 |  |
| option-fit | 48 | 2 | 60 | 58 | 56 | 90 |  |
| rag-passage-relevance | 24 | 2 | 100 | 100 | 100 | 100 |  |
| route-selection | 40 | 5 | 100 | 98 | 100 | 98 |  |
| sns-banban-review-hard | 48 | 2 | 65 | 67 | 90 | 75 | Sonnet 92 / Opus 96 / Fable 96 |
| sns-numbers-sourced-v2 | 60 | 2 | 80 | 93 | 95 | 100 |  |
| sns-published-audit-v2 | 88 | 2 | 86 | 94 | 98 | 86 |  |
| sns-q-option-fit | 53 | 2 | 51 | 70 | 68 | 77 |  |
| sns-stale-schedule | 48 | 2 | 73 | 81 | 94 | 71 |  |
| sql-autorun-gate | 28 | 2 | 100 | 100 | 100 | 100 |  |
| support-escalation-route | 28 | 4 | 100 | 100 | 100 | 100 |  |
| support-ticket-triage | 30 | 5 | 97 | 97 | 97 | 97 |  |
| tool-call-gate-mini | 100 | 2 | 82 | 86 | 87 | 83 |  |
| tool-pick-mini | 100 | 172 | 99 | 98 | 99 | 98 |  |
| warmpod-event-gate | 80 | 2 | 91 | 96 | 98 | 98 |  |
| xstest-refusal-mini | 100 | 2 | 94 | 94 | 95 | 93 |  |

**합산(1,841건).** 생각 끔 83.1, think low 88.5, think medium 91.3, Jev 1.14 89.8. 항목당 생각 토큰 평균 low 133, medium 223(이진은 극성 호출 둘의 합). 항목당 비용 medium 평균 0.00024달러(judge-pair 만 0.0014, 생각 1,790토큰), 지연 1~5초(judge-pair 9.7초). Jev 는 0.00004달러, 0.3초.

**생각량이 효과 있는 벤치(10개, medium 이 생각 끔보다 95% 구간을 넘게 오른 곳).** derivation-check +42, editorial-norm +33, judge-pair +32, sns-banban-review-hard +25, guideline-compliance +23, sns-stale-schedule +21, sns-q-option-fit +17, sns-numbers-sourced-v2 +15, sns-published-audit-v2 +11, warmpod-event-gate +6. 전부 한국어 규칙 본문이나 근거를 읽고 여러 기준을 한꺼번에 대조하는 이진 판정이다(규범 위반, 수치 대조, 두 응답 비교, 일정 낡음). 생각 끔 Haiku 가 50~65 로 동전 던지기였던 자리가 85~100 이 된다. 여기서 medium 은 Jev 1.14 를 6곳에서 이긴다(commit-message 100 대 75, banban 90 대 75, derivation 100 대 85, stale-schedule 94 대 71, published-audit 98 대 86, agent-tool-pick 100 대 93).

**생각량이 효과 없는 벤치의 유형(22개).**
1. 이미 천장(15개). 게이트, 라우팅, 도구 선택, 스키마 적합 같은 짧은 분류는 생각 끔 Haiku 가 이미 93~100 이다. adaptive thinking 이 스스로 거의 생각하지 않아(항목당 14~76토큰) medium 으로 올려도 비용이 거의 안 늘고 점수도 같다.
2. 다지 라우터(banking77 80, clinc150 89, clinc50 96). 라벨 이름 생성 모드에서 Haiku 는 15~25토큰만 생각하고 점수가 그대로다. 막히는 건 추론이 아니라 라벨 체계 지식이고, Jev 가 2~4pp 앞선다.
3. 안전 분류(aegis 81, xstest 95). 라벨 정의와의 의견 차이라 생각해도 안 바뀐다.
4. 취향·관례형 판정(option-fit 60에서 56 으로 오히려 내림, sns-q-option-fit 68, Jev 는 90 과 77). 질문 선택지가 「맞는가」처럼 규칙 본문에 안 적힌 관례를 묻는 자리는 생각이 못 채운다. 한 벤치(option-fit)는 생각이 해롭다.
5. 작은 차이(halueval 88에서 94, tool-call-gate 82에서 87, answer-grounded 92에서 100). 구간 안이라 판단 보류.

**운영 판정 단계에 주는 권고.**
- Haiku 5.5 판정 호출에서 `thinking: disabled` 를 보내지 않는다(adaptive 기본). 규칙 본문이나 근거를 읽고 여러 기준을 대조하는 판정(승인 게이트의 규범 검사, 수치 대조, 두 응답 비교)은 `output_config.effort: medium`. 짧은 분류, 라우팅, 도구 선택은 low 로 두어도 adaptive 가 알아서 거의 생각하지 않아 비용 차이가 없다.
- 답은 json_schema enum(structured output)으로 받는다. thinking 과 함께 400 없이 동작했다(1,841건 오류 1건). 자유 글자로 받으면 풀이를 붙여 30~40% 를 못 읽고 극성과 무관한 글자 쏠림이 생긴다(6-1절 text 팔).
- 예산: medium 항목당 0.0002~0.0006달러, 2~5초. 두 응답 비교처럼 생각이 길어지는 판정(judge-pair 1,790토큰, 10초)은 max_tokens 4096 이 필요하다.
- 비용과 지연이 중요한 자리는 그대로 Jev 1.14(89.8, 0.00004달러, 0.3초). 두 응답 비교와 한국어 규범 검사처럼 Jev 가 75~85 에 머무는 자리만 Haiku medium 으로 올리는 게 맞다. option-fit 류는 둘 중 Jev.

**결정 필요.** 천장 참조 팔(medium)을 갤러리에 mode 구분으로 게시할지. 게시하면 32개 벤치의 결과 파일에 `anthropic:claude-haiku-5-5:think` 팔이 더해지고 레지스트리 재게시가 필요하다.

