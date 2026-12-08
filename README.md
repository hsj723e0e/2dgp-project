📎 **발표 자료**: [3차 발표자료 개발진행보고](documents/%EB%82%98%EB%A7%8C%EC%9D%98%20%EC%9A%B0%EC%A3%BC%EA%B3%B5%EB%B0%A9%203%EC%B0%A8%20%EB%B0%9C%ED%91%9C.pptx?raw=true) · [2차 발표자료 개발진행보고](documents/%EA%B0%9C%EB%B0%9C%EC%A7%84%ED%96%89%EB%B3%B4%EA%B3%A0.pptx?raw=true) · [1차 발표자료 PDF](documents/%EB%B0%9C%ED%91%9C%EC%9E%90%EB%A3%8C.pdf) · [기획서 PDF](documents/%EA%B8%B0%ED%9A%8D%EC%84%9C.pdf)

📎 **깃 통계**: [개발감사보고서](documents/git-audit-report.html) file:///C:/dev/2DGP_project/git-audit-report.html

1차 발표: https://www.youtube.com/watch?v=1Wmip-6BfUY

2차 발표: https://www.youtube.com/watch?v=sCiKfOYbg6U

3차 발표: https://www.youtube.com/watch?v=sQ1LYGdxp8w

# 나만의 우주공방

행성에서 자원을 캐고, 우주선 공방에서 장비를 만들어 손님에게 판매하거나 대여하는 2D 게임입니다.
튜토리얼이 끝나면 20분 동안 공방을 운영합니다. 거래와 탐사로 재료를 모아 개인 최상급 장비를 제작하고 최대 +5까지 강화할 수 있습니다.

## 실행

```powershell
python -m pip install -r requirements.txt
python main.py
```

Python + pico2d로 만들었습니다. 전체 화면 메뉴에서 **Play**를 누르면 튜토리얼이 시작되고, 완료하면 본게임으로 이어집니다. 한글 폰트가 필요한 환경에서는 `SPACE_WORKSHOP_FONT`에 TTF 파일 경로를 지정할 수 있습니다.

## 기본 조작

| 입력 | 동작 |
| --- | --- |
| WASD / 방향키 | 이동 |
| E / Enter | 가까운 시설 이용, 착륙선 입구에서 우주선으로 귀환 |
| R | 캐릭터 인벤토리 열기·닫기, 가방에서 탐사 장비 착용 |
| E 길게 누르기 | 행성에서 가까운 광맥 채굴 |
| Space / 마우스 좌클릭 | 행성에서 드릴로 근접 공격 |
| 좌클릭 / 우클릭 / Shift+클릭 | 보관함에서 같은 종류의 아이템을 1개 / 10개 / 전체 이동 |
| F9 | 튜토리얼 완료 처리 |

## 주요 기능

- **제작·보관** — 작업대 슬롯을 해제해 장비를 제작합니다. 완성품은 가방으로 자동 회수됩니다. 가방은 3×3, 장비 진열대는 장비 종류를 함께 보관하는 7×4 보관함입니다.
- **판매·대여** — 주문 게시판에서 손님마다 다른 주문과 보상을 확인합니다. 판매로 코인을 벌고, 대여에 성공하면 손님에 따라 재료나 한시적인 운영 효과를 얻습니다. 우주 관광객은 구매만 합니다.
- **장비 성장** — 같은 종류의 초급·중급·에픽 장비를 하나씩 모아 고출력 코어 6개와 조합하면 개인 최상급 장비를 만들 수 있습니다. 탐사 성능은 한 등급 아래 장비의 +3 강화가 다음 등급의 +0과 같습니다.
- **행성 탐사** — 행성 항로에서 목적지를 고르고, 도착한 뒤 출입문을 통해 탐사에 나갑니다. 수성부터 해왕성, 태양까지 9곳에서 광맥과 몬스터를 만납니다. 채굴 속도, 피해 감소, 산소 유지 시간은 착용한 장비에 따라 달라집니다. 광맥은 행성별로 30초마다 갱신됩니다.
- **미니언 파견** — 미니언에게 탐사 장비를 착용시켜 자원을 모아 오게 할 수 있습니다. 장비 성능이 부족하면 일찍 귀환해 수확량이 줄어듭니다.

## 기획 변경

공방에서 장비를 만들고 주문을 처리하는 초기 기획에 직접 탐사와 미니언 파견을 추가했습니다. 직접 채굴하거나 파견으로 모은 재료가 공방 제작으로 이어지고, 제작·강화한 장비로 더 어려운 행성에 도전합니다. 시세 변동 기획은 취소했고, 판매와 대여의 차이는 손님별 보상과 기간제 효과에 반영했습니다.

## 발표 영상

1차 발표: https://www.youtube.com/watch?v=1Wmip-6BfUY

2차 발표: https://www.youtube.com/watch?v=sCiKfOYbg6U

## 에셋 출처와 기획 참고 자료

파편·불꽃·할퀴기·분출·독성 구름은 [PixelFX](https://github.com/patch-gg/pixelfx)의
실제 효과를 투명 스프라이트시트로 내보내 사용합니다. 게임 실행 시 별도 Node.js 설치나
네트워크 연결은 필요하지 않습니다. 원본 리비전·효과 목록·MIT 라이선스는
`asset/pixelfx/NOTICE.md`와 `asset/pixelfx/LICENSE`에 포함했습니다.

[Moonlighter 공식 소개](https://store.steampowered.com/app/606150/Moonlighter/)의 탐사·판매·시설 재투자 흐름과
[Shop Titans 공식 업데이트](https://playshoptitans.com/news/version-13-0-0-release-notes)의
고급 제작용 재료 획득 경로를 참고했습니다. 수치는 이 게임의 20분 제한에 맞춰 설계했습니다.

GitHub의 [PixelFX](https://github.com/patch-gg/pixelfx) MIT 효과를 투명 스프라이트로 내보내 번개 충전·낙뢰·화염·얼음·회전 베기·충격 이펙트로 표시합니다.
