---
title: "G2B pre-spec links need next-generation single notice URLs"
date: "2026-06-06"
category: "integration-issues"
problem_type: "integration_issue"
module: "g2b_client"
tags:
  - "g2b"
  - "pre-spec"
  - "detail-link"
  - "performance"
---

# G2B Pre-Spec Links Need Next-Generation Single Notice URLs

## Problem

사전규격공개 결과에서 API가 상세 URL을 제공하지 않으면 기존 구현은 `index.jsp?keyword=...` 검색 URL로 대체했다. 이 링크는 상세 화면으로 바로 연결되지 않아 사용자가 공고를 확인하기 어렵다.

공고 수집도 공고 유형, 업무 구분, 키워드 조합을 순차 요청해서 키워드나 체크 항목이 늘어날수록 느려졌다.

## Root Cause

사전규격공개 API는 상세 URL 필드를 항상 내려주지 않는다. 사전규격 등록번호는 차세대 나라장터의 `/link/PNPE027_01/single/` 경로에 `bidPbancNo`로 전달해야 상세 링크로 더 안정적으로 이동한다.

수집 속도는 네트워크 요청 대기 시간이 대부분이므로 순차 루프가 병목이었다.

## Solution

사전규격공개와 외자규격공개에서 상세 URL이 없으면 다음 형식으로 링크를 만든다.

```text
https://www.g2b.go.kr/link/PNPE027_01/single/?bidPbancNo=<등록번호>&bidPbancOrd=000
```

공고 수집은 유형, 업무, 키워드 조합별 API 요청을 `ThreadPoolExecutor`로 병렬 실행한다. 결과 병합은 기존 조합 순서대로 수행해서 UI 결과 순서가 매번 흔들리지 않게 유지한다.

## Prevention

새 공고 유형을 추가할 때는 다음을 확인한다.

- API가 상세 URL 필드를 제공하는지
- URL이 없을 때 사용할 나라장터 링크 경로
- 업무 구분과 키워드 조합이 늘어날 때 요청 수가 얼마나 증가하는지
- 병렬 처리 후에도 결과 순서가 안정적으로 유지되는지
