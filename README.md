📎 **발표 자료**: [3차 발표자료 개발진행보고](documents/%EB%82%98%EB%A7%8C%EC%9D%98%20%EC%9A%B0%EC%A3%BC%EA%B3%B5%EB%B0%A9%203%EC%B0%A8%20%EB%B0%9C%ED%91%9C.pptx?raw=true) · [2차 발표자료 개발진행보고](documents/%EA%B0%9C%EB%B0%9C%EC%A7%84%ED%96%89%EB%B3%B4%EA%B3%A0.pptx?raw=true) · [1차 발표자료 PDF](documents/%EB%B0%9C%ED%91%9C%EC%9E%90%EB%A3%8C.pdf) · [기획서 PDF](documents/%EA%B8%B0%ED%9A%8D%EC%84%9C.pdf)

📎 **깃 통계**: [개발감사보고서](documents/git-audit-report.html) file:///C:/dev/2DGP_project/git-audit-report.html

1차 발표: https://www.youtube.com/watch?v=1Wmip-6BfUY

2차 발표: https://www.youtube.com/watch?v=sCiKfOYbg6U

3차 발표: https://www.youtube.com/watch?v=sQ1LYGdxp8w

# 나만의 우주공방

기획서의 공방을 내려다보기 시점으로 구현한 Python + pico2d 프로젝트입니다.
작업복·고글 차림의 주인공으로 공방을 이동하며 장비를 제작·판매·대여합니다.
20분 동안 코어와 칩을 모아 개인 최상급 장비를 제작하고 최대 +5까지 강화하는 것이 목표입니다.

## 실행

```powershell
python -m pip install -r requirements.txt
python main.py
```

Windows의 맑은 고딕을 자동으로 사용합니다. 다른 환경에서는 한국어 TTF 폰트의 경로를
`SPACE_WORKSHOP_FONT` 환경 변수로 지정할 수 있습니다.

## 조작

| 입력 | 동작 |
| --- | --- |
| WASD / 방향키 | 상하좌우 이동, 두 방향을 함께 누르면 대각선 이동 |
| E / Enter | 가까운 시설 이용, 근처 시설이 없으면 캐릭터 인벤토리, 열린 화면 닫기 |
| ↑ / ↓ 또는 W / S | 시설 화면의 항목 선택 |
| ← / → | 게시판의 판매 장비 선택 |
| Space | 제작·강화 실행, 판매 장비 선택 확정 |
| 1 / 2 | 작업대 필요 재료 투입 |
| 1 / 2 / 3 | 게시판 판매 / 대여 / 거절 (관광객은 판매만) |
| Tab | 게시판 주문·대여 현황, 강화 장치의 분류 전환 |
| F10 | 코인을 99,999로, 기본 재료 1·2·3과 정밀제어칩·고출력 코어를 각각 999로 설정 |
| 마우스 왼쪽 버튼 | 항목 선택, 보관함·가방 사이 1개 이동, 돌아가기 |
| 마우스 오른쪽 버튼 | 보관함·가방 사이 10개 이동 |
| Shift + 클릭 | 클릭한 종류의 아이템 전체 이동 |
| Esc | 시설 화면 닫기, 공방 화면에서 종료 |

작업대에서 초급·중급·고급 장비를 제작하고 재료 보관대에서 재료와 보상을 보관합니다.
주문 게시판에서는 판매·대여·거절을 선택하고 진열대에서는 종류별 보관함에 장비를 보관하거나 가방으로 꺼냅니다.
강화 장치에서는 개별 기본 장비 강화, 개인 장비 조합 제작·강화를 이용할 수 있습니다.
보유·요구 수량 비교에서 충족한 보유량은 청록색, 요구량은 금색, 부족한 보유량은 붉은색으로 강조됩니다.
초기 자금은 100코인이며, 현재 코인은 화면 우상단에 표시됩니다.
새 게임을 시작하면 고철 드릴·보급형 우주복·소형 산소통을 각각 하나씩 가방에 지급합니다.
재료 보관대에는 재활용 부품 8개·전자회로 6개를 지급합니다. 첫 작업대에 100코인을 투자한 뒤에도 첫 주문을 제작할 수 있습니다.

## 캐릭터 인벤토리와 보관함

근처에 이용할 시설이 없을 때 E / Enter를 누르면 3×3, 총 9칸의 가방이 열립니다.
E / Enter / Esc 또는 닫기 버튼으로 닫습니다. 시설 근처에서는 해당 시설을 우선 이용합니다.
가방이 열려 있는 동안 이동은 멈추고 제작·대여 시간은 계속 흐릅니다.
장비는 한 개당 한 칸을 차지하며 개별 강화 단계가 표시됩니다.
재료와 코어·칩은 같은 종류끼리 수량 제한 없이 한 칸에 겹쳐 보관합니다.
수상한 상자는 획득 즉시 열어 효과를 적용하며 가방 칸을 사용하지 않습니다.
개인 최상급 장비도 각각 가방 한 칸을 사용합니다. 코인은 칸을 사용하지 않습니다.

장비 진열대 왼쪽에서 9종 장비 중 하나를 선택하면 전용 7×4, 총 28칸 보관함이 열립니다.
보관함과 함께 가방을 표시하며 좌클릭은 1개, 우클릭은 최대 10개, Shift+클릭은
클릭한 종류의 장비 전체를 반대편으로 옮깁니다. 목적지의 빈칸만큼 이동하며 강화 단계를 유지합니다.
선택한 종류의 장비만 해당 보관함에 넣을 수 있습니다. 이동 시 고유 번호와 강화 단계를 유지합니다.
판매·대여와 기본 장비 강화에는 가방에 있는 장비를 사용합니다.
보관함의 장비를 거래하려면 먼저 가방으로 꺼냅니다.
가방이 가득 차면 보관함의 장비나 가방에 없는 종류의 재료·보상을 꺼낼 수 없습니다.
가방에 같은 종류의 재료·보상 묶음이 이미 있으면 수량을 합쳐 꺼낼 수 있습니다.
F10은 코인을 99,999로, 기본 재료 1·2·3과 정밀제어칩·고출력 코어를 각각 999로 설정합니다. 새 재료 종류를 위한 칸이 부족하면
필요한 수만큼 가방의 장비를 종류별 보관함으로 옮깁니다. 보관함에도 공간이 없으면
기존 재료·코인만 충전하고 공간 부족을 알립니다.

재료 보관대에는 재활용 부품·고급 복합소재·전자회로·정밀제어칩·고출력 코어·미확인 상자마다
전용 1×1 슬롯이 하나씩 있어 총 6칸을 표시합니다. 가방의 재료·보상을 클릭하면 해당 종류의
보관 칸으로 이동하고, 보관 칸을 클릭하면 가방으로 꺼냅니다. 좌클릭은 1개, 우클릭은 최대 10개,
Shift+클릭은 묶음 전체를 옮깁니다.
재료 목록 선택과 구매 기능은 제거했습니다. 제작·강화에는 가방에 꺼낸 재료·보상을 사용합니다.

## 장비 제작

| 장비 | 재활용 부품 | 고급 복합소재 | 전자회로 | 제작 시간 | 기본 판매가 |
| --- | --- | --- | --- | --- | --- |
| 고철 드릴 | 2 | — | 1 | 10초 | 80 |
| 보급형 우주복 | 3 | — | 2 | 12초 | 110 |
| 소형 산소통 | 2 | — | 2 | 10초 | 90 |
| 합금 드릴 | — | 2 | 1 | 14초 | 200 |
| 강화 우주복 | — | 3 | 2 | 16초 | 280 |
| 순환형 산소통 | — | 2 | 2 | 14초 | 220 |
| 초경합금 드릴 | 2 | 3 | 2 | 24초 | 520 |
| 고내압 탐사복 | 3 | 4 | 3 | 30초 | 720 |
| 고효율 산소 재생기 | 2 | 3 | 3 | 26초 | 580 |

고급 판매 장비는 일반 재료 세 종류로 제작합니다. 칩은 개인 장비 성장에 사용합니다.

작업대 오른쪽 보유 목록에서 장비를 선택합니다. 보유 수량은 캐릭터 가방과 해당 장비 보관함의 수량을 합산합니다.
아래에는 선택 장비의 필요 재료만 표시됩니다. 재료를 클릭하거나 1 / 2 / 3을 누르면
해당 재료의 필요 수량 전체가 조합 슬롯에 들어가며 보유 수량이 즉시 줄어듭니다.
충족한 슬롯은 밝은 청록색 테두리로 강조합니다. 슬롯을 클릭해 해제하거나
장비 선택을 바꾸거나 화면을 닫으면 제작 전 투입한 재료가 반환됩니다.
모든 재료를 넣은 뒤 제작 버튼 또는 Space를 누르면 제작을 시작합니다.
작업대는 4개 슬롯을 제공하며 해제한 슬롯마다 장비 하나를 동시에 제작할 수 있습니다. 메뉴를 닫고 공방을 이동해도 제작 시간은 흐릅니다.
제작 시간이 끝나면 완성품이 자동으로 캐릭터 가방에 추가됩니다. 가방이 가득 찼다면
완성품은 작업대에서 대기하며, 빈칸이 생기면 자동으로 회수하고 다음 제작을 할 수 있습니다.
장비 진열대의 목록에는 종류별 보관 수량이 표시됩니다.

## 기본 장비 개별 강화

강화 장치의 기본 장비 강화 분류에서 3×3 가방에 있는 장비 한 개를 클릭해 선택합니다.
선택한 장비는 금색 테두리로 강조하며, 오른쪽에 현재·다음 강화 단계와 숫자를 강조한 비용을 표시합니다.
코인으로 강화 버튼 또는 Space를 누르면 선택한 장비의 강화 단계가 올라갑니다.
강화 최대치는 +5입니다. +1~+5 순서의 코인 비용은 초급 12·20·32·55·85,
중급 28·45·70·110·165, 에픽 60·90·135·200·290입니다.
강화 단계당 대여 성공률은 기존처럼 2%p 증가합니다.
여러 장비를 함께 대여하면 선택한 장비들의 평균 강화 단계로 성공률을 계산하고 최대 98%를 적용합니다.

## 개인 최상급 장비

강화 장치에서 Tab 또는 개인 최상급 장비 분류를 선택합니다.
플라스마 드릴·첨단 탐사복·자급형 생명유지장치를 각각 하나씩 제작할 수 있습니다.
같은 종류의 초급·중급·에픽 장비를 각각 1개씩, 고출력 코어 6개와 함께 사용합니다.
예: 고철 드릴 + 합금 드릴 + 초경합금 드릴 + 고출력 코어 6개 → 플라스마 드릴.
작업대처럼 조합 슬롯과 오른쪽 개인 장비 목록을 표시합니다.
장비 슬롯을 클릭하면 가방이 열리며 소모할 개별 장비를 직접 선택합니다. 보관함의 장비는 먼저 꺼냅니다.
투입한 장비 슬롯을 다시 클릭하면 선택을 해제하고, 코어 슬롯은 한 번에 6개를 선택합니다.
선택만으로 재료가 소모되지는 않으며, 제작 시작 시 선택한 장비 3개와 코어 6개를 한 번만 차감합니다.
선택한 장비의 강화 단계는 제작 결과로 이전하지 않으며 최상급 장비는 +0으로 완성됩니다.
제작 시간은 20초이고, 화면을 닫아도 계속 진행됩니다. 완성품은 가방으로 자동 회수합니다.
가방이 가득 차면 완성 상태로 대기하다 빈칸이 생길 때 회수합니다.
각 개인 장비는 한 개씩만 제작할 수 있고, 이미 제작 중인 종류를 중복 결제할 수 없습니다.
강화 장치의 분류는 기본 장비 강화·개인 최상급 장비 두 개입니다.
개인 장비 +1~+5 비용은 코인 120·200·320·480·700과 칩 2·3·5·8·12개입니다.
+5까지 총 1,820코인과 칩 30개를 사용합니다. 표시 성능은 실제 드릴·방어·산소 성능 비율을 반영합니다.
개인 장비는 개인 보유 상태로 관리되며 기본 거래 재고와 구분됩니다.

## 손님 주문

게시판마다 현재 방문한 손님 1명의 주문이 표시됩니다. 중앙 게시판의 첫 손님은 초보 작업자입니다.
중앙 주문 게시판의 좌측과 우측에 점선으로 표시된 추가 게시판이 있습니다.
추가 게시판의 점선·구매 후 이미지는 기존 대비 가로·세로 50% 크기이며 클릭 범위와 바닥 충돌도 축소됩니다.
클릭하거나 가까이서 E / Enter를 눌러 열고, 좌측은 고출력 코어 5개, 우측은 10개로 해제합니다.
코어는 가방에서 차감하며 보관대에 있는 코어는 먼저 꺼냅니다. 버튼이나 Space로 한 번만 지불합니다.
해제하면 완성된 게시판이 나타나고 별도의 손님이 즉시 방문합니다.
세 게시판은 주문·다음 방문 시간을 독립적으로 유지하며, 다른 게시판을 보는 동안에도 손님이 방문합니다.
판매·대여·거절은 현재 열어 둔 게시판에만 적용합니다. 대여 현황과 거래 재고는 공방 전체에서 공유합니다.
새 게임을 시작하면 추가 게시판은 다시 잠깁니다.
거래하거나 주문을 거절하면 8초 후 다음 손님이 방문합니다. 미처리 주문은 손님이 기다리는 동안 유지됩니다.
새로 생성되는 주문은 첫 3분에 초급 장비, 3~8분에 초급·중급 장비, 8분 이후에 모든 판매 장비를 요청합니다.
첫 안내 손님은 초보 작업자입니다. 이후 방문 확률은 초반 3분에 65 / 20 / 10 / 4 / 1%,
3분 이후에는 40 / 30 / 15 / 10 / 5%입니다.
순서는 초보 작업자 / 전문 탐사원 / 우주 관광객 / 정보상 / 수상한 상인입니다.
초반 예외로 전문 탐사원도 초급 장비를 요청하며, 수상한 상인은 초급 3종을 각각 하나씩 요청합니다.
초반 이후 수상한 상인은 현재 해금된 장비 중 서로 다른 4종을 요청합니다.

| 손님 | 요청 |
| --- | --- |
| 초보 작업자 | 초급 3종에서 총 1~2개, 중복 가능 |
| 전문 탐사원 | 중급·고급 6종에서 총 1~2개, 중복 가능 |
| 우주 관광객 | 초급·중급·고급 9종에서 총 4개, 중복 가능 |
| 수상한 상인 | 현재 해금된 장비 중 서로 다른 4종을 각 1개 (첫 3분에는 3종) |
| 정보상 | 초급·중급·에픽에서 총 1~2개, 중복 가능 (진행 시간에 따라 등급 제한) |

게시판은 요청 장비를 `보급형 우주복 × 2`처럼 표시하고, 아래에 보유 아이템의 사진과 수량을 표시합니다.
요청하지 않은 보유 아이템은 사진·종류 배지·수량을 흑백으로 표시하고, 보유량이 0인 요청 품목 옆에는 빨간색 `없음!`을 표시합니다.
오른쪽 보상 영역은 판매·대여 두 칸으로 나누고 코인·칩·코어·상자 이미지와 수량으로 표시합니다.
우주 관광객은 판매 전용이며 판매 보상과 판매 버튼만 표시합니다. 키보드 2번으로도 대여할 수 없습니다.
우상단 보유 코인과 대여 현황의 보상에도 같은 코인·아이템 이미지를 사용합니다.
`1` 판매를 선택하면 ↑ ↓로 요청 항목을 고르고 ← →로 사용할 보유 장비를 선택한 뒤
Space 또는 선택 확정 버튼으로 판매합니다. `2` 대여를 선택하면 3×3 캐릭터 가방이 열립니다.
주문과 관계없는 아이템은 어둡게 표시하며 요구 장비를 수량만큼 클릭하면 즉시 대여를 시작합니다.
선택 중인 장비를 다시 클릭하면 선택을 해제합니다. 같은 장비 한 개를 중복 선택할 수 없습니다.
요청 장비가 모두 준비되어야 거래할 수 있습니다. 판매 시 선택한 장비를 즉시 차감하고 코인을 받습니다.
`3` 또는 거절 버튼으로 주문을 거절합니다.

기본 판매가는 위 제작 표의 고정 가격을 따릅니다.
우주 관광객은 장비 합계 가격의 1.3배로 판매합니다.
정보상에게도 다른 손님처럼 장비 판매 또는 대여를 선택합니다.
정보상 대여에 성공하면 60초 동안 모든 판매가가 1.2배가 됩니다.
효과가 발동하기 전부터 기다리던 손님과 다른 게시판에서 체결하는 판매에도 적용합니다.
관광객 1.3배 → 정보상 효과 1.2배 순서로 계산하며 각 단계에서 소수 코인을 버립니다.

## 대여

게시판에서 `2` 또는 대여 버튼으로 주문 전체를 대여합니다. 장비는 즉시 가용 재고에서 차감되며,
메뉴를 닫고 이동하거나 다른 거래를 진행하는 동안에도 대여 시간이 흐릅니다.
계약 종료 시 성공하면 장비와 보상을 캐릭터 가방으로 받고, 실패하면 대여한 장비를 분실합니다.
가방이 가득 차면 반납 대기 상태가 되며 빈칸이 생길 때 장비부터 한 개씩 반환합니다.
칩·코어는 장비 반환 후 보상 종류를 넣을 칸이 생기거나 같은 보상 묶음이 이미 있으면 지급합니다.
정보상과 수상한 상인의 효과 보상은 결과 판정 즉시 발동하며, 가방이 가득 차도 장비만 반납 대기합니다.
반납 대기 중 성공 판정을 다시 하거나 이미 받은 장비·보상을 중복 지급하지 않습니다.
결과는 자동으로 한 번만 처리됩니다. `Tab` 또는 대여 현황 버튼으로 진행 시간·반납·분실 결과를 확인합니다.
대여 현황에서 ↑ ↓ 또는 마우스로 계약을 선택할 수 있습니다.

| 손님 | 대여 시간 | 성공 보상 |
| --- | --- | --- |
| 초보 작업자 | 45초 | 장비 수량만큼 정밀제어칩 |
| 전문 탐사원 | 70초 | 장비 수량 + 고급 장비 수량만큼 고출력 코어 |
| 우주 관광객 | 대여 불가 | 판매가 1.3배인 판매 전용 손님 |
| 정보상 | 60초 | 60초 동안 모든 판매가 1.2배 |
| 수상한 상인 | 80초 | 수상한 상자 1개, 즉시 열어 60초 동안 대여 성공률 100% |

기본 성공률은 90%이며, 개별 장비 선택 화면에서 강화 단계를 반영한 성공률을 미리 확인합니다.
계약 시작 시 선택 장비·성공률·보상을 저장하며, 성공 시 같은 장비가 같은 강화 단계로 돌아옵니다.
진열대에서는 종류별 보관 수량과 가방을 확인합니다.
수상한 상자의 100% 효과는 대여 시작 시각이 아니라 계약 결과 시각을 기준으로 적용합니다.
효과를 얻기 전 체결한 계약도 효과 중 결과가 나오면 성공하고, 효과 중 체결해도 만료 후 결과가 나오면 기본 확률로 판정합니다.
효과가 끝나는 시각부터는 적용하지 않습니다. 처리 프레임이 늦어져도 계약 예정 결과 시각을 사용합니다.
동시에 결과가 나오는 계약은 상자 보상을 먼저 처리합니다.
같은 효과를 다시 얻으면 획득 시점부터 60초로 갱신하며, 두 효과는 동시에 적용할 수 있습니다.

발동 시 공방과 행성 화면 상단에 공통 배너를 표시하고 10초 후 숨깁니다.
수상한 상자는 닫힘 → 열리기 시작 → 반쯤 열림 → 완전 열림의 4프레임을 재생합니다.
애니메이션과 알림은 조작을 막지 않으며 화면을 닫거나 장비를 반납받아도 효과를 중복 지급하지 않습니다.
새 게임을 시작하면 효과와 알림을 초기화합니다.

## 운영 시간과 결과

한 판은 20분이며 공방 좌상단에서 남은 시간을 확인할 수 있습니다. 마지막 1분은 붉은색으로 표시됩니다.
시간이 끝나면 종료 시점까지 완료된 대여를 정산하고 개인 장비 강화 단계·표시 성능,
판매 건수·제작 회수 수량·대여 성공·분실·미종료 대여와 보유 코인을 결과 화면에 표시합니다.
운영 종료 시점까지 완성되고 가방 공간이 있는 장비는 자동 회수하며 이후 거래·제작·강화가 종료됩니다.
결과 화면에서 R / Enter 또는 새 게임 버튼으로 초기 자금 100코인과 초급 장비 3종을 가진 새 세션을 시작합니다.

## 파일

- `main.py` — pico2d 실행, 입력 처리, 화면과 시설 메뉴 표시
- `player.py` — 이동 속도, 발 위치 충돌, 방향별 걷기 애니메이션
- `workshop.py` — 공방의 이동 영역, 시설 배치와 안내 내용
- `game_state.py` — 가방·보관함 재고, 코인·제작·대여와 공간 대기 처리
- `inventory_panel.py` — 3×3 가방, 종류별 7×4 장비 보관함과 재료·보상 전용 6칸 보관대
- `orders.py` — 손님별 주문 수량·종류 생성
- `customer_board.py` — 현재 손님의 주문 게시판
- `enhancement_panel.py` — 개별 장비 강화, 개인 장비 조합 제작·강화 화면
- `personal_forge.py` — 개인 장비 조합 슬롯·개별 재료 장비 선택·20초 제작 표시
- `session_results.py` — 최종 성장 결과와 운영 실적, 새 게임 시작
- `ui.py` — 시설 화면의 공통 색상과 사각형 그리기
- `asset/bg_workshop_room.png` — 내려다보기 공방 배경, 1280×720
- `asset/player_walk.png` — 4방향 주인공 스프라이트 시트, 256×384
- `documents/` — 기획서와 발표 자료

주인공 시트는 위에서부터 아래·왼쪽·오른쪽·위 방향이며, 각 행에 64×96 크기의
대기·걷기·중간·걷기 프레임 4개가 있습니다. 이동 속도는 초당 570픽셀(기존의 3배)이며 대각선도
같은 속도로 이동합니다. 발 아래의 충돌 영역을 기준으로 벽과 가구를 통과하지 못합니다.

배경과 주인공은 ImageGen 내장 도구로 제작했습니다. 배경에는 기존 에셋의 색감과
공방 구성을 참조해 열린 바닥 공간을 가진 내려다보기 시점을 요청했습니다.
주인공에는 초보 작업자 초상화의 작업복·고글 외형과 투명 배경의 4방향 걷기 시트를 요청했습니다.

## 아이템 단계와 종류 표시

| 단계 | 아이템 | 테두리 |
| --- | --- | --- |
| 1 | 재활용 부품·고급 복합소재·전자회로 | 흰색 |
| 2 | 고철 드릴·보급형 우주복·소형 산소통 | 연두색 |
| 3 | 합금 드릴·강화 우주복·순환형 산소통 | 파란색 |
| 4 | 초경합금 드릴·고내압 탐사복·고효율 산소 재생기 | 보라색 |
| 5 | 플라스마 드릴·첨단 탐사복·자급형 생명유지장치 | 노란색 |

아이템 우측 상단의 배지로 장비 종류와 기본 재료 3종을 구분합니다.
주황색 드릴 날·하늘색 헬멧·청록색 O₂ 기호를 남색 바탕과 밝은 테두리에 표시합니다.
기본 재료 1·2·3은 황금색 톱니바퀴 배지로 통일합니다.
가방과 보관함의 선택 표시는 단계 테두리 바깥에 별도 테두리로 표시합니다.
인벤토리·보관함·제작·강화·주문·결과 화면에서 같은 표시를 사용합니다.

종류 아이콘은 내장 ImageGen으로 생성한 투명 PNG를 64×64로 정규화했습니다.
에셋은 `asset/ui_category_drill.png`, `asset/ui_category_suit.png`, `asset/ui_category_oxygen.png`입니다.
생성에 사용한 공통 프롬프트와 종류별 subject는 다음과 같습니다.

```text
Create one production-ready square category badge asset matching the bottom row of the supplied approved game UI mockup. The supplied image is a visual reference. ONLY draw the badge, with no inventory tile, item sprite, text captions, or scenery. Dark navy filled square with subtly clipped pixel corners, a clean bright pale outline, and one large flat bold glyph filling most of the interior. Crisp low-detail pixel-art edges, designed to stay readable at 24x24 pixels. Transparent outside the badge silhouette. Keep the three category badges visually consistent. {subject}

drill subject = An orange spiral drill bit pointing diagonally upward-right, matching the bottom-left badge in the reference. Use orange #FFA600. No text.
suit subject = A sky-blue astronaut helmet outline with a bold visor and short flat collar, matching the bottom-middle badge in the reference. Use sky blue #77DAFF. No text.
oxygen subject = A turquoise oxygen-cylinder silhouette with a thick top valve. Bold dark navy O₂ printed clearly on the cylinder body, matching the bottom-right badge in the reference. Use turquoise #24E4D2. The only text is O₂.
```

기본 재료 배지는 `asset/ui_category_parts.png`, `asset/ui_category_composite.png`,
`asset/ui_category_circuit.png`에 저장하며, 기존 종류 배지를 참조해 내장 ImageGen으로 생성했습니다.
생성 프롬프트는 다음과 같습니다.

```text
Create one production-ready square material-category badge matching the supplied existing game badge reference. The reference defines the dark navy filled square, clipped pixel corners and bright pale outline. Only draw this badge with one large flat bold material glyph inside, filling most of the interior. Crisp simple pixel-art edges and strong shapes, readable at 24x24 pixels. Transparent outside the badge silhouette. No scenery, no inventory item sprite, no captions, no letters or numbers. {subject}

parts subject = A warm amber-yellow mechanical cogwheel with a large dark circular centre, indicating recycled mechanical parts. Use amber #FFC45C.
composite subject = Three clearly separated stacked metal plates shown diagonally in isometric view, indicating advanced composite material. Use pale lavender #B6A5FF with a few darker separating edges.
circuit subject = A bright green microchip with a solid square centre and four short thick pins on each side, indicating electronic circuits. Use lime green #A4F56B with a dark square cutout in the centre.
```


코인 에셋 `asset/ui_coin.png`는 내장 ImageGen으로 생성한 투명 PNG를 64×64로 정규화했습니다.
생성 프롬프트는 다음과 같습니다.

```text
Use case: stylized-concept. Asset type: currency icon for a pixel-art space workshop crafting game. Draw ONE gold coin, shown almost front-facing with a slight three-quarter thickness. Bold circular silhouette, warm golden face, bright yellow top-left rim highlight, darker amber stepped rim and a few simple pixel reflections. A single recessed four-point star engraved in the centre suggests space exploration. Crisp chunky pixel-art edges, limited gold palette, strong contrast and simple readable shapes suitable for display at 24x24 or 32x32 pixels. Coin centred and occupying 85 percent of the square canvas. No letters, no numerals, no text, no extra coins, no floating sparkles, no drop shadow, no frame or badge. Genuine transparent background. Production-ready standalone game currency sprite.
```


### 중앙 주문 표지판

주문 게시판은 중앙 바닥의 독립형 표지판입니다. 가까이에서 E 또는 Enter로 이용합니다.
받침대만 이동을 막으며, 캐릭터와 표지판의 앞뒤 위치에 따라 그리는 순서를 바꿉니다.
위치와 크기는 `workshop.py`의 `ORDER_SIGN_POSITION`, `ORDER_SIGN_SIZE`에서 조정합니다.

내장 ImageGen으로 기존 공방 배경을 참조해 생성했습니다.
`asset/bg_workshop_room.png`는 벽 게시판을 제거한 1280×720 배경이며,
`asset/order_sign.png`는 투명 배경의 160×160 표지판입니다.
생성 프롬프트는 다음과 같습니다.

```text
Background edit prompt
Precisely edit the supplied 1280x720 pixel-art space workshop background. Remove ONLY the large dark rectangular noticeboard with cyan side lights in the upper central wall, between the left workbench and right equipment rack. Replace that noticeboard and its frame with matching ordinary dark navy metal wall panels, seams, bolts and the existing warm overhead light. Preserve the room geometry, perspective, floor grid, furniture, shelves, spacecraft window, plants, all other objects, lighting and pixel-art style exactly. The floor remains entirely empty. Do not add a new board or sign anywhere. Keep the original full composition and 16:9 framing, ideally the same 1280x720 dimensions. This is a background cleanup so a separate freestanding sign sprite can be placed on the central floor at runtime.

Sign sprite prompt
Generate a single standalone freestanding order notice sign sprite for the supplied pixel-art space workshop. The supplied room image is a style and perspective reference only. Draw ONLY a small industrial metal noticeboard supported by one sturdy central metal post and a wide stable low base with two short feet. Three-quarter front view matching the room furniture, with the top edge slightly visible. Rectangular board with warm brass metal edging, dark navy display face, a few small pinned cream order cards and tiny teal status lights. No words, letters, numerals, readable text or symbols that resemble writing. The full board, post and feet must be visible. Chunky crisp pixel art, warm amber and cyan lighting, suitable for a 144x144 pixel world prop. Transparent background, no surrounding room, no floor tile, no separate shadow. Square composition, the sign occupies almost the entire height and the feet sit close to the bottom edge with a small transparent margin. One asset only.
```

고급 장비의 기본 판매 가격은 초경합금 드릴 520, 고내압 탐사복 720, 고효율 산소 재생기 580코인입니다.


### 고급 장비 에셋 생성 기록

내장 ImageGen으로 같은 종류의 중급 장비를 스타일 참조하여 각각 생성한 뒤,
128×128 투명 PNG로 정규화했습니다.
저장 경로는 `asset/eq_drill_advanced.png`, `asset/eq_suit_advanced.png`,
`asset/eq_oxygen_advanced.png`입니다.

```text
drill
Use case: stylized-concept. Production-ready equipment inventory sprite for a pixel-art space workshop game. The supplied image is a style and same-category reference only. Create ONE new higher-grade item. Subject: A heavy-duty tungsten-carbide industrial handheld drill, spiral pointed carbide bit facing left, dark gunmetal body with violet armor panels and small cyan indicators. Sturdy pistol grip. Clearly stronger than the reference alloy drill, using a physical metal bit. Match the reference chunky pixel-art outlines, limited palette, stepped highlights, item scale and perspective. Entire item centered, fill 85 percent of square canvas, all parts inside the frame. Transparent background. No floor, no shadow, no text, no category badge, no border, no yellow legendary styling. Crisp silhouette readable at 48 pixels.

suit
Use case: stylized-concept. Production-ready equipment inventory sprite for a pixel-art space workshop game. The supplied image is a style and same-category reference only. Create ONE new higher-grade item. Subject: A high-pressure exploration spacesuit shown front-facing, empty display suit with helmet, reinforced violet and charcoal pressure armor, pale grey joint seals and a large dark blue visor. Compact practical industrial protective suit. Match the reference chunky pixel-art outlines, limited palette, stepped highlights, item scale and perspective. Entire item centered, fill 85 percent of square canvas, all parts inside the frame. Transparent background. No floor, no shadow, no text, no category badge, no border, no yellow legendary styling. Crisp silhouette readable at 48 pixels.

oxygen
Use case: stylized-concept. Production-ready equipment inventory sprite for a pixel-art space workshop game. The supplied image is a style and same-category reference only. Create ONE new higher-grade item. Subject: A high-efficiency oxygen regenerator backpack, front three-quarter view, two compact violet and silver cylinders, central filtration cartridge, dark flexible hose connecting the valves, small cyan indicator lights. Readable breathing equipment silhouette. Match the reference chunky pixel-art outlines, limited palette, stepped highlights, item scale and perspective. Entire item centered, fill 85 percent of square canvas, all parts inside the frame. Transparent background. No floor, no shadow, no text, no category badge, no border, no yellow legendary styling. Crisp silhouette readable at 48 pixels.
```


## 행성 탐사

공방 화면 오른쪽 위의 **행성 항로** 버튼으로 항로 화면을 엽니다.
목적지를 선택한 뒤 가방에서 드릴·우주복·산소 장치를 하나씩 직접 선택합니다.
기본·중급·고급·개인 최상급 장비 모두 사용할 수 있습니다.
장비가 가방에 있어야 출발하며, 보관함의 장비는 먼저 꺼냅니다.
비행 시작에 성공하면 항로 창이 자동으로 닫힙니다.
우상단 창문에서 비행 전반부에는 출발 행성이 점점 작아져 멀어집니다.
후반부에는 목적지 행성이 나타나 점점 커지고, 도착하면 창문을 가득 채웁니다.
첫 출발지는 지구이며 이후에는 실제 도착해 있던 행성을 출발지로 사용합니다.
도착하면 공방 중앙 문 위에 **해당 행성에 도착했습니다**를 표시합니다.
착용 장비 확인과 출입 버튼은 항로 창에서 중앙 출입문으로 옮겼습니다.
문을 클릭하면 장비 3종과 **우주선 밖으로 나갈까요?** 확인창이 열립니다.
나가기를 누르면 캐릭터가 장애물을 피해서 문으로 걷고, 문이 열린 뒤 안으로 들어가며 행성으로 전환합니다.
취소하면 공방에 남습니다. 비행 중·장비 미착용·다른 목적지 선택 상태에서는 나갈 수 없습니다.
출입 연출 중에는 다른 조작을 막고 제작·대여·운영 시간은 계속 흐릅니다.
공방 시설은 비행 중에도 이용할 수 있습니다. 탐사에 나가기 전 선택 장비를 다시 확인합니다.

| 목적지 | 채집 자원 | 비행 |
| --- | --- | --- |
| 수성 | 재활용 부품·전자회로 | 4초 |
| 금성 | 재활용 부품·전자회로 | 5초 |
| 지구 | 전자회로 | 3초 |
| 화성 | 재활용 부품·전자회로 | 5초 |
| 목성 | 고급 복합소재·재활용 부품 | 7초 |
| 토성 | 고급 복합소재·재활용 부품 | 8초 |
| 천왕성 | 고급 복합소재·전자회로 / 칩 추가 발견 | 9초 |
| 해왕성 | 고급 복합소재·재활용 부품 / 칩 추가 발견 | 10초 |
| 태양 | 고급 복합소재·전자회로 / 코어 추가 발견 | 12초 |

일반 광맥은 자원 5개를 담고 있습니다. 위험 광맥은 채굴 도중 폭발해 남은 자원이 사라질 수 있습니다.
광맥을 전부 캐면 천왕성에서 25%, 해왕성에서 35%로 정밀제어칩 1개,
태양에서 20%로 고출력 코어 1개를 추가로 발견할 수 있습니다.
발견에 성공하면 같은 희귀 재료는 칩 75초·코어 150초 후 다시 발견할 수 있습니다.
이 간격은 플레이어 탐사와 모든 미니언 파견에 공유하며, 재입장으로 초기화되지 않습니다.
대여 보상에는 이 간격을 적용하지 않습니다. 탐사에서 발견한 희귀 재료도 구조 시 잃습니다.

목성·토성·천왕성·해왕성·태양은 걸어서 탐사할 수 있는 SF 채굴 지대로 표현합니다.
각 목적지마다 별도의 1280×720 픽셀아트 배경을 사용합니다.

### 탐사 조작

| 입력 | 동작 |
| --- | --- |
| WASD / 방향키 | 이동 |
| E 길게 누르기 | 가까운 광맥 채집, 이동하면 중단 |
| Space / 좌클릭 | 드릴 근접 공격 |
| I / 인벤토리 버튼 | 가방 열기·닫기 |
| 착륙선 입구에서 E / Enter | 우주선으로 귀환 |
| Esc | 가방 닫기, 귀환 안내 |

채집 자원은 기존 가방에 바로 합쳐집니다. 같은 자원 묶음은 수량을 합치며 새 종류에는 빈칸이 필요합니다.
빈칸이 없으면 해당 광맥 채집을 중단합니다. 귀환 후 보관·제작·강화에 사용할 수 있습니다.
가방을 열어도 산소와 위험 요소의 시간은 흐릅니다.
체력이 0이 되면 공방으로 구조되고 이번 탐사 채집물을 잃습니다.
출발 전 보유 자원과 장비는 보존합니다. 정상 귀환 시 채집물이 유지됩니다.
우주선에서 다시 하선하면 체력·산소가 충전되며, 광맥 잔량은 행성별 30초 갱신 시각까지 유지합니다.
기존 20분 운영 시간은 비행·탐사 중에도 계속 흐릅니다.

### 장비 성능과 위험 요소

장비 등급 값은 초급 1, 중급 2, 고급 3, 개인 최상급 4입니다.
탐사 성능은 모든 종류에서 **n단계 +3 = 다음 단계 +0**입니다. +4와 +5는 다음 단계 +0보다 좋습니다.
`3 × (등급-1) + 강화 단계`를 공통 성능 지점으로 사용해 드릴·방어·산소량·산소 소모를 보간합니다.
+0 드릴 배율은 1·1.6·2.6·4.2, 우주복 피해 배율은 1·0.74·0.5·0.3입니다.
산소 장치의 +0 기본 용량은 100·125·150·200이고 장비 소모 배율은 1·0.9·0.78·0.64입니다.
4단계 +3도 동일 규칙으로 확장해 드릴 5.8배, 피해 0.18배, 산소량 250, 장비 소모 배율 0.52를 적용합니다.
지구 → 금성·화성 → 수성 → 목성 → 토성 → 천왕성 → 해왕성 → 태양의 환경 산소 소모는 초당 1·1.2·1.4·1.7·1.9·2.2·2.4·3입니다.
실제 소모량은 환경 소모 × 산소 장비 소모 배율입니다. 같은 장비라면 상위 행성에서 더 빨리 닳고, 높은 등급·강화는 이를 완화합니다.
광맥은 지구 기준 1.6초에서 태양 6.72초까지 단단해지며, 드릴 배율과 행성 특수 채굴 규칙을 추가 반영합니다.

- 지구 딱정벌레는 650픽셀 안의 채집 소리에 반응하며, 다른 행성 몬스터는 750픽셀 안의 채집 소리에 반응합니다. 공격 방식과 사거리는 종류별로 다릅니다.
- 가스 분출 지점은 11초 주기이며 분출 전 2초간 노란 전조를 표시합니다. 분출은 1.5초 지속되고 원 밖으로 피할 수 있습니다.
- 불안정 광맥은 처음부터 깊게 갈라진 전용 이미지로 구분하며 노란 원은 표시하지 않습니다. 누적 채집 시간이 행성 경도의 2배에 도달하면 느낌표 경고가 뜨고 1.5초 뒤 폭발합니다. 무장 전에는 쉬면 누적 부담이 줄어듭니다. 폭발 반경은 115픽셀입니다.
- 산소가 0이면 초당 체력 9를 잃습니다. 체력이 남아 있을 때 착륙선으로 돌아가 귀환할 수 있습니다.

### 탐사 에셋 생성 기록

내장 ImageGen으로 참고 화면의 픽셀아트 시점·색감에 맞춰 생성했습니다.
9개 배경은 `asset/bg_planet_*.png`, 투명 소품은 `asset/explore_ship.png`,
`asset/explore_deposit.png`, `asset/explore_alien.png`입니다.
우주복 4방향 이동 시트는 `asset/player_exploration.png`이며 256×384, 64×96 셀 16개입니다.
드릴 효과음 `asset/explore_drill.wav`는 코드로 합성한 0.2초 기계음입니다.

생성 프롬프트는 다음과 같습니다.

```text
asset/bg_planet_mercury.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Mercury, charcoal grey cratered rock, harsh white sunlight, scorched cliffs, sparse amber glints. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_venus.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Venus, yellow ochre volcanic rock and sulphur haze, ochre cliffs, distant orange glowing fissures restricted to edges. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_earth.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Earth, abandoned blue-green industrial scrapyard on rocky ground, tiny circuit fragments, sparse moss and broken machinery confined to map edges. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_mars.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Mars, rust-red rocky desert, red sandstone cliffs, fine dust, distant dark basalt debris. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_jupiter.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Jupiter fictional science-fiction solid mining island above swirling cream and orange gas clouds, brown layered rock terrain, gas clouds around edges. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_saturn.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Saturn fictional science-fiction solid mining island above pale golden gas clouds, warm beige stone ground, ring fragments and gas clouds visible beyond outer edges. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_uranus.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Uranus fictional solid frozen mining island, turquoise ice and pale cyan rock, dark teal crevices confined to edges, cold stars beyond cliffs. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_neptune.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Neptune fictional solid frozen mining island, deep cobalt and indigo rock, blue ice, edge cliffs above dark storm clouds. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/bg_planet_sun.png
Use case: stylized-concept. Asset type: playable 1280x720 wide pixel-art space mining game background. The supplied screenshot is only a perspective and pixel-art style reference. Theme: Sun fictional shielded dark basalt mining island above solar plasma, black-red rock terrain, fiery golden plasma beyond outer cliffs, orange light around edges. Three-quarter top-down view with NO horizon. One broad rectangular traversable mining plateau filling the canvas. The central 85 percent is flat continuous ground with subtle small cracks, pebbles and surface texture ONLY, spacious enough for player and runtime resource sprites. Jagged low cliff edges and decorative rocks stay inside outermost 6 percent of image. Keep the landing area at left-center and all paths across center empty. Crisp chunky pixel art, dark navy outlines, clear navigable ground. No spaceship, no people, no creatures, no large crystal nodes, no interface, no minimap, no text, no labels, no icons, no foreground obstacles in playable center. 16:9 landscape.

asset/explore_ship.png
Use case: stylized-concept. Create a single standalone transparent PNG game sprite. The reference is a visual style reference for a space mining game. A small landed industrial spaceship with silver armored hull, amber cockpit and a warm glowing open front hatch, two landing feet and short ramp extending toward bottom-right. Three-quarter top-down view. One complete standalone spaceship. No ground or shadow. Crisp chunky pixel-art edges, dark outline, sparse highlights, navy shadows, amber/cyan accents matching the reference. Centered square composition, all parts visible, use 85 percent of canvas. No HUD, no words, no letters, no border, no surrounding scene.

asset/explore_deposit.png
Use case: stylized-concept. Create a single standalone transparent PNG game sprite. The reference is a visual style reference for a space mining game. One compact jagged dark rock outcrop with vivid teal mineral crystals embedded in it, suitable for a mineable resource node in a top-down game. Chunky silhouette and a few bright crystal facets. No floor or shadow. Crisp chunky pixel-art edges, dark outline, sparse highlights, navy shadows, amber/cyan accents matching the reference. Centered square composition, all parts visible, use 85 percent of canvas. No HUD, no words, no letters, no border, no surrounding scene.

asset/explore_alien.png
Use case: stylized-concept. Create a single standalone transparent PNG game sprite. The reference is a visual style reference for a space mining game. One small hostile alien beetle with magenta-purple armored carapace, four squat legs, glowing orange eyes and small pointed mandibles, facing down-right in three-quarter top-down view. Readable full creature silhouette. No floor or shadow. Crisp chunky pixel-art edges, dark outline, sparse highlights, navy shadows, amber/cyan accents matching the reference. Centered square composition, all parts visible, use 85 percent of canvas. No HUD, no words, no letters, no border, no surrounding scene.

asset/player_exploration.png
Edit this pixel-art player walk sprite sheet into a space exploration version of the same protagonist. Preserve EXACTLY the 4 columns by 4 rows grid, all 16 frame positions, frame dimensions and direction rows. Top row faces down, second faces left, third faces right, fourth faces up. Within each row frame 1 standing, frames 2-4 walking. Replace work clothes with a compact pale silver spacesuit, dark navy joints, amber helmet rim, clear blue visor revealing the same brown-haired face and goggles in front frames, small oxygen backpack on back frames. Keep exact body size, foot baseline, pose silhouettes, pixel scale and transparent margins of each original cell. No rearranging, no overlapping adjacent cells, no text, no borders. Genuine transparent background, sheet aspect ratio 2:3. Each cell logically 64x96, full sheet 256x384. Crisp pixel art matching the original.
Transparency cleanup
Remove the entire grey-brown gradient background from this sprite sheet, making all space outside the 16 astronaut silhouettes genuinely transparent. Preserve every astronaut pixel, all exact positions, the 4 by 4 grid, the full canvas framing, aspect ratio, colors, poses and cell baselines. Do not redraw, scale or move characters. No shadows or glows outside the figures. Deliver a transparent PNG sprite sheet.
```


### 체력·산소 상태 게이지 에셋

내장 ImageGen으로 제작한 `asset/ui_mining_health.png`와 `asset/ui_mining_oxygen.png`를 사용합니다.
두 파일은 투명 여백을 정리한 320×78 PNG입니다.
하트와 산소통 아이콘으로 게이지를 구분하고 실제 체력·산소량에 따라 내부 채움과 현재·최대 숫자가 바뀝니다.
산소 부족 상태는 붉은색으로 강조합니다.

생성 프롬프트는 다음과 같습니다.

```text

asset/ui_mining_health.png
Use case: stylized-concept. Asset type: a single empty horizontal HUD meter frame for a pixel-art sci-fi mining game. A clearly recognizable bright red pixel heart icon in the left badge. Pale silver frame with warm brass tiny corner rivets and red accent notches. Draw one compact wide rectangular industrial meter frame with a larger square icon badge on the left, connected to a long horizontal EMPTY dark navy inset meter well on the right. Crisp chunky pixel-art, clean 2-3 pixel stepped outer edges, high readability, restrained mechanical detail. Overall frame silhouette approximately six times wider than tall. The empty meter well is a SIMPLE straight rectangular region, starts 25 percent from the left, ends 95 percent from left, spans 32 to 68 percent of the total height. Keep that exact clear rectangular region uninterrupted so runtime code can draw a colored fill over it. No filled colored meter, no bars inside, no numerals, no captions, no words other than the O₂ symbol if specified. One complete frame only, no variants, no sheet. Center the frame on genuine transparent background with no scenery, no drop shadow or glow outside. Wide composition.

asset/ui_mining_oxygen.png
Use case: stylized-concept. Asset type: a single empty horizontal HUD meter frame for a pixel-art sci-fi mining game. A clearly recognizable small cyan oxygen cylinder with dark navy O₂ symbol in the left badge. Pale silver frame with cyan accent notches and tiny brass corner rivets. Draw one compact wide rectangular industrial meter frame with a larger square icon badge on the left, connected to a long horizontal EMPTY dark navy inset meter well on the right. Crisp chunky pixel-art, clean 2-3 pixel stepped outer edges, high readability, restrained mechanical detail. Overall frame silhouette approximately six times wider than tall. The empty meter well is a SIMPLE straight rectangular region, starts 25 percent from the left, ends 95 percent from left, spans 32 to 68 percent of the total height. Keep that exact clear rectangular region uninterrupted so runtime code can draw a colored fill over it. No filled colored meter, no bars inside, no numerals, no captions, no words other than the O₂ symbol if specified. One complete frame only, no variants, no sheet. Center the frame on genuine transparent background with no scenery, no drop shadow or glow outside. Wide composition.
```

## 발표 영상

1차 발표: https://www.youtube.com/watch?v=1Wmip-6BfUY

2차 발표: https://www.youtube.com/watch?v=sCiKfOYbg6U


## 미니언 구매와 장비 착용

공방 오른쪽 아래의 미니언 실루엣을 클릭하면 구매 창이 열립니다.
왼쪽부터 각각 1,000 / 5,000 / 10,000코인이 필요하며 한 번씩 구매할 수 있습니다.
구매 전에는 점선 로봇 실루엣을, 구매 후에는 완성된 미니언을 표시합니다.
구매한 미니언을 다시 클릭하면 가방과 드릴·우주복·산소 장치 착용 칸을 표시합니다.
가방의 장비를 클릭하면 착용·교체하고, 착용 칸을 클릭하면 해제합니다.
드릴은 손에 들고 우주복은 몸에 착용하며 산소 장치는 몸 옆에 표시됩니다.
공방과 장비 UI 미리보기에 실제 장비 종류가 즉시 반영됩니다.

미니언에게 착용시키면 장비가 가방에서 빠지고 빈칸이 생깁니다.
착용 칸을 클릭하면 같은 장비가 고유 번호와 강화 단계를 유지한 채 가방으로 돌아옵니다.
가방이 가득 차면 해제할 수 없으며, 빈칸을 만든 뒤 다시 해제합니다.
장비 한 개는 한 명만 착용할 수 있습니다. 캐릭터 장비를 미니언에게 주면 캐릭터에서 해제됩니다.
다른 미니언의 장비는 해당 미니언의 착용 칸에서 해제한 뒤 옮깁니다.
미니언이 착용한 장비는 해제해서 가방으로 돌려받은 뒤 보관·판매·대여할 수 있습니다.
가방이 가득 차도 같은 종류의 장비 교체는 기존 장비와 맞교환하므로 가능합니다.
장비 창은 E / Enter / Esc 또는 닫기로 닫으며 열려 있는 동안 플레이어 이동이 멈춥니다.
새 게임을 시작하면 미니언 구매 상태와 착용 장비가 초기화됩니다.


## 탐사 채굴·몬스터·가스 애니메이션

E를 누르고 있으면 장착한 드릴로 가까운 광맥을 채굴합니다.
채굴 중에는 플레이어의 자세와 드릴이 움직이고 충돌 불꽃과 채굴 파편이 나타납니다.
광맥 하나는 자원 5개를 담고 있으며, 5~4개 / 3~2개 / 1개에서 각각 다른 이미지로 표시합니다.
전량 채집하면 해당 광맥이 사라집니다. 자원별 광맥 에셋 15개와 몬스터 걷기·할퀴기
스프라이트시트는 이 프로젝트용으로 생성했습니다.

몬스터는 행성별 전용 이동·공격 시트를 사용합니다. 지구는 근접 물기이며, 다른 행성의 투사체·돌진·범위 공격은 아래 행성별 규칙을 따릅니다.
공격이 닿기 전에 물러나면 피할 수 있습니다.
가스 분출구는 작은 분출이 차츰 커진 다음 녹색 가스가 솟아오르고 독성 구름이 퍼집니다.
실제 분출 중에 가까이 있으면 피해를 받습니다.

파편·불꽃·할퀴기·분출·독성 구름은 [PixelFX](https://github.com/patch-gg/pixelfx)의
실제 효과를 투명 스프라이트시트로 내보내 사용합니다. 게임 실행 시 별도 Node.js 설치나
네트워크 연결은 필요하지 않습니다. 원본 리비전·효과 목록·MIT 라이선스는
`asset/pixelfx/NOTICE.md`와 `asset/pixelfx/LICENSE`에 포함했습니다.


## 미니언 파견

행성 항로 화면에서 목적지를 고른 뒤 **미니언 파견**을 누릅니다.
구매한 미니언 중 하나를 선택해 보냅니다. 장비가 부족하거나 없어도 파견할 수 있지만 버티지 못하면 조기 귀환합니다.
파견을 보내면 공방 화면으로 돌아오며 미니언이 원래 자리에서 문까지 걸어갑니다.
이동 후 채집을 시작하면 해당 행성 카드가 행성 이름·미니언 번호·진행 막대·남은 시간으로 바뀝니다.
행성을 클릭하면 각 미니언의 진행 상황을 확인하고 채집 중 귀환을 요청할 수 있습니다.
여러 미니언을 같은 행성 또는 서로 다른 행성에 동시에 보낼 수 있습니다.

기본 채집 시간은 45초에 행성 위험도당 8초를 더한 값이며 자원 종류별 기본 수확량은 5개입니다.
드릴과 산소 장비는 채집 시간을 줄이고 우주복은 수확량과 채집 시간을 개선합니다. 미니언도 +3 = 다음 등급 +0이며 +4는 더 빠릅니다.
파견 시작 시 장비·강화·행성에 따른 계획 시간·수확량·생존 가능 시간을 저장합니다. 미니언이 자리로 복귀할 때까지 착용 장비를 고정합니다. 출발 후 개인 장비를 강화해도 이미 출발한 파견의 결과는 바뀌지 않습니다.
중간 귀환 시 진행률에 해당하는 일반 자원 수량만 가져옵니다.
외행성 파견을 끝까지 마치면 천왕성 8.75%·해왕성 12.25%로 칩 1개,
태양 7%로 코어 1개를 추가 발견할 수 있습니다. 희귀 재료는 보관대 도착 시 한 번 판정하며,
일반 채집량 표시의 목표 수량에는 포함하지 않습니다. 조기 귀환·중도 귀환은 완주하지 않았으므로 이 희귀 보상을 판정하지 않습니다.

채집을 마치면 문으로 귀환해 재료 보관대까지 걸어가 자원을 넣고 원래 자리로 돌아옵니다.
보상은 재료 보관함에 직접 한 번만 들어가며 캐릭터 가방 공간을 사용하지 않습니다.
화면을 닫거나 플레이어가 밖을 탐사하는 동안에도 파견은 계속 진행됩니다.
새 게임을 시작하면 파견 상태가 초기화됩니다.


미니언 보행은 이동 방향에 맞춘 발 내딛기·무릎 굽힘·팔 움직임을 사용하며,
우주복을 입어도 양쪽 다리가 따로 움직입니다.
플레이어의 Space / 좌클릭 공격은 드릴을 들어 휘두르고 복귀하며 타격 순간에 피해를 적용합니다.
불안정한 광맥은 폭발 전에 깜빡이는 느낌표를 표시하고, 폭발 시 PixelFX의
`explosions/small-explosion` 효과로 불꽃·충격·연기·파편을 표시합니다.


## 작업대 슬롯 잠금 해제

작업대 위쪽의 작업대 1~4 탭을 클릭하거나 Tab으로 슬롯을 전환합니다.
네 슬롯은 처음에 잠겨 있으며, 각각 100 / 1,000 / 2,000 / 5,000코인으로 한 번씩 해제합니다.
잠긴 슬롯에서 잠금 해제 버튼 또는 Space를 누르면 코인을 지불하고 사용할 수 있습니다.

각 슬롯은 선택한 장비·투입 재료·제작 시간을 독립적으로 관리합니다.
슬롯을 바꿔도 투입한 재료가 유지되며, 작업대 화면을 닫으면 아직 제작을 시작하지 않은
모든 슬롯의 재료를 돌려받습니다. 제작 중인 작업은 화면을 닫아도 계속됩니다.
완성품은 제작 완료 순서로 가방에 자동 회수하며 가방이 가득 차면 각 슬롯에서 대기합니다.
위쪽 슬롯 탭과 공방 상단에서 제작 진행 상황을 확인할 수 있습니다.
새 게임을 시작하면 슬롯 잠금도 초기화됩니다.


미니언 채집 상태 막대는 남은 시간과 실제 채집량(현재/목표)을 5초씩 번갈아 표시하며,
전환 구간에서는 0.45초 동안 부드럽게 교차 페이드합니다.
행성 카드의 채집량은 해당 행성에 파견한 미니언의 합계이고, 오른쪽 상세 목록은 각 미니언의 수량입니다.


## 20분 경제 밸런스 검증 (2026-11-22, 이전 규칙의 기록)

판매로 운영 자금을 벌고, 대여로 개인 장비용 희귀 재료를 모으며, 탐사·파견은
일반 제작 재료와 가끔 발견하는 희귀 보너스를 공급하도록 역할을 정했습니다.
초반에는 첫 주문 판매와 첫 미니언, 중후반에는 개인 장비 제작·강화를 목표로 합니다.
모든 시설·미니언과 개인 장비 +5을 한 판에 전부 완성하는 것을 기준으로 삼지 않았습니다.

[Moonlighter 공식 소개](https://store.steampowered.com/app/606150/Moonlighter/)의 탐사·판매·시설 재투자 흐름과
[Shop Titans 공식 업데이트](https://playshoptitans.com/news/version-13-0-0-release-notes)의
고급 제작용 재료 획득 경로를 참고했습니다. 수치는 이 게임의 20분 제한에 맞춰 설계했습니다.

`python -B tools/simulate_balance.py --seeds 50`으로 세 가지 경로를 각 50회 비교할 수 있습니다.
기존 50회 실행 결과는 `tools/balance_report.json`에 있습니다.
아래 수치는 개인 장비 조합 제작, 가격 변동 기능 제거와 관광객 판매 전용·정보상/상자 효과·새 방문 확률을 적용하기 전의 결과입니다.
현재 고정 가격 규칙의 경제 검증 결과로 사용하지 않습니다.
이번 변경 후에는 세 경로를 각 3회 실행해 시뮬레이터가 끝까지 동작하는 것을 확인했습니다.
이 소규모 검증만으로 새 규칙의 전체 경제 밸런스가 검증됐다고 보지는 않습니다.

| 경로 | 첫 미니언 중앙값 | 개인 장비 제작 성공 | 제작 성공 회차의 첫 개인 장비 중앙값 | 종료 코인 중앙값 |
| --- | --- | --- | --- | --- |
| 판매 중심 | 7분 10초 | 목표로 삼지 않음 | — | 6,381 |
| 첫 미니언 구매 후 판매·대여 병행 | 7분 10초 | 40/50회 | 15분 38초 | 4,028 |
| 대여 우선 | 13분 04초 | 47/50회 | 13분 53초 | 4,026 |

이 실험은 실제 인벤토리·채굴·제작·대여·파견 API와 무작위 손님·분실 판정을 사용합니다.
치트와 재료 구매를 사용하지 않고, 시작 탐사 장비를 거래하지 않습니다.
작업대 하나와 미니언 하나로 운영하며 메뉴·이동 시간을 고정값으로 계산합니다.
안전한 광맥을 골라 채굴하고 몬스터 대신 탐사당 전투 시간 12초를 부과하므로,
숙련된 경제 운영을 가정한 비교 실험입니다. 전투 생존율·초보자의 판단 시간·재미를 검증한 사람의 플레이 테스트는 아닙니다.
개인 장비 제작 이후의 채굴 속도 증가도 실험에 적용하지 않았습니다.

밸런스 수치 위치: 제작·강화·손님 등장·대여 보상은 `game_state.py`, 판매가·대여 시간은 `orders.py`,
행성 자원·발견 확률·발견 간격은 `exploration.py`, 미니언 가격·동선은 `minions.py`입니다.


## 손님 효과 알림 에셋

기본 내장 ImageGen 도구로 새로 생성했습니다(참조 기반 generate, CLI 미사용).
게임 코드가 한글 문구와 보상 아이콘을 표시하므로 배너 원본에는 문자를 넣지 않았습니다.

- `asset/ui_customer_effect_banner.png`: 640×128 투명 배너. 금색·청록색 효과 문구를 함께 사용합니다.
- `asset/ui_suspicious_chest_open.png`: 256×256 투명 시트. 128×128 셀 4개를 위에서부터 행 순서로 재생합니다.
- `asset/ui_suspicious_chest_open.json`: 프레임 좌표와 5fps, 반복 없음 설정.
- `customer_effects.py`: 10초 배너, 2.2초 상자 표시, 두 알림 동시 배치.

배너 생성 최종 프롬프트:

```text
Use case: stylized-concept. A single wide horizontal notification banner frame for a pixel-art sci-fi space workshop game. Dark navy rectangular centre with a large completely EMPTY area for runtime Korean text, pale silver stepped pixel borders, restrained warm brass corner rivets and thin turquoise and gold accent strips. A small square badge recess at left for a runtime icon. Clean chunky pixel art matching industrial space game HUD frames. Approximately 7:1 silhouette, centered on transparent background. No words, no letters, no numbers, no icon in the recess, no scenery, no drop shadow, no extra variants. One complete banner frame, full outline visible.
```

상자 생성 최종 프롬프트(기존 `item_secret.png`을 외형 참조 이미지로 제공):

```text
Use case: stylized-concept. Create an exact 2 columns by 2 rows sprite sheet of FOUR sequential opening animation frames of the mystery chest in the supplied reference. The reference defines the same blue-grey sci-fi chest with brass rim and dark teal front panel. Read top left to top right then bottom left to bottom right. Frame 1 fully closed with the golden question mark. Frame 2 lid beginning to lift with a narrow golden light seam. Frame 3 lid halfway open with warm cyan/gold light from inside. Frame 4 lid fully open with a bright contained golden interior and a few small sparkles. Each of the four cells is exactly equal sized, square, with the chest centered at the same scale and its base aligned to the same baseline. Entire chest and lid stay within each cell with transparent margins. True transparent background in all gaps, no grid lines, no labels, no numbering, no captions, no scenery. Crisp chunky pixel art, full sheet square. Do not add additional chests or frames.
```

행성 광맥은 첫 도착부터 행성별 30초 간격으로 갱신됩니다. 우주선 귀환·재출입이나 다른 행성으로의 이동은 채굴 잔량과 갱신 시각을 초기화하지 않습니다. 행성 밖에서 채굴 중이거나 우주선 안에 있어도 갱신 시간이 흐릅니다.


## 창문 행성·출입문 에셋과 연출

내장 ImageGen 도구의 generate 모드로 제작했습니다(CLI 미사용).
공방 배경을 문 에셋의 스타일 참조로 사용했습니다.
원본 투명 PNG를 그대로 저장하고 JSON 프레임 좌표로 잘라 표시합니다.

- `asset/window_planets.png` / `asset/window_planets.json`: 1254×1254, 418×418 셀 9개. 수성·금성·지구·화성·목성·토성·천왕성·해왕성·태양 순서.
- `asset/workshop_airlock.png` / `asset/workshop_airlock.json`: 1254×1254, 627×627 셀 4개. 닫힘부터 완전 열림까지.
- `airlock.py`: 창문 내부 클리핑과 행성 확대, 출입 확인, 장애물 회피 경로, 문 열림과 캐릭터 퇴장.
- 새 게임에서 비행 위치와 문 연출을 초기화합니다. 기존 행성별 30초 광맥 갱신은 유지합니다.

행성 시트 최종 프롬프트:

```text
Use case: stylized-concept. Pixel-art sprite sheet for a sci-fi workshop game's spacecraft window. Exactly THREE columns and THREE rows, nine equal square cells. One complete isolated circular celestial body centered in each cell, same diameter about 70 percent of cell width, transparent margins. Reading row-major: Mercury grey cratered rock; Venus ochre yellow swirling cloud sphere; Earth blue oceans green continents white clouds; Mars rusty red; Jupiter tan cream striped gas giant with red storm; Saturn pale gold gas giant with rings contained entirely within its cell; Uranus pale cyan; Neptune deep blue; Sun glowing orange yellow star with contained small corona. Crisp chunky pixel art, coherent upper-left lighting, no text, no labels, no gridlines, no background stars or scenery. True transparent background. Full sheet square, exact regular 3 by 3 layout, all bodies entirely contained in their cells.
```

출입문 최종 프롬프트:

```text
Use case: stylized-concept. Create a 2 columns by 2 rows sprite sheet, four equally sized square cells, of the SAME industrial sci-fi sliding airlock door in four sequential animation states. Reference image defines pixel-art style and navy metal/brass/cyan palette only, do not reproduce the room. Row-major: fully closed double sliding door; one third open; two thirds open; fully open with a dark navy-black passage. Each cell has identical outer metal frame, identical dimensions and position, front view with slight top-down view of small floor threshold. Door is tall, sturdy navy metal with brass corner brackets and small cyan side lamps, wide enough for one character. Outer frame and threshold never move, only the two central sliding panels retract left/right. All cells transparent outside the outer frame. Entire frame stays inside each cell with margins. Crisp chunky pixel art, no text, no labels, no arrows, no room, no characters. Exact regular 2 by 2 sheet.
```


## 행성별 탐사 규칙과 몬스터

난이도는 실제 천문 거리 계산을 사용하지 않고 지구 → 금성·화성 → 수성 → 목성 → 토성 → 천왕성 → 해왕성 → 태양 순서입니다.
광맥 8개의 위치가 행성별로 다르며, 몬스터는 광맥·착륙 지점과 겹치지 않는 위치에 분산 생성됩니다.
장비 등급·개별 강화에 따른 드릴 속도·방어·산소 이점은 유지합니다. 희귀 보상 확률과 행성별 30초 자원 갱신도 유지합니다.

| 행성 | 몬스터 / 수 / 체력 | 공격 | 기준 채굴 시간 | 채굴 규칙 |
| --- | --- | --- | --- | --- |
| 지구 | 초원 딱정벌레 / 1마리 / 60 | 근접 물기 | 1.60초 | E를 길게 눌러 채굴 |
| 금성 | 산성 주머니벌레 / 2마리 / 100 | 독액 투사체 | 2.16초 | 연속 채굴 시 부식 · 쉬면 회복 |
| 화성 | 붉은 돌진수 / 2마리 / 100 | 목표 지점 돌진 | 2.16초 | 광맥 화살표 방향에서 빠르게 채굴 |
| 수성 | 열기 도마뱀 / 3마리 / 140 | 방향 고정 화염 부채꼴 | 2.56초 | 과열되기 전에 E를 놓고 냉각 |
| 목성 | 번개 부유체 / 4마리 / 180 | 예고된 목표 지점 번개 | 3.20초 | 방전이 멎는 동안 채굴 |
| 토성 | 고리 수호자 / 5마리 / 220 | 주변 회전 공격 | 4.00초 | 보호막이 열릴 때 채굴 |
| 천왕성 | 빙하 거인 / 6마리 / 260 | 목표 지점 강타 | 4.80초 | 얼음 껍질을 먼저 깨고 채굴 |
| 해왕성 | 심해 추적자 / 7마리 / 300 | 추적 탄환 | 5.76초 | 압력 막대가 차면 E를 놓아 획득 |
| 태양 | 태양 정령 / 8마리 / 340 | 주변 대폭발 | 6.72초 | 짧게 채굴하고 냉각을 반복 |


기준 시간은 +0 초급 드릴의 순수 진행 시간입니다. 부식·약점·냉각·방전·보호막·얼음 껍질·압력 해제는 별도로 적용됩니다.
화성은 광맥에 표시된 화살표 쪽에 서면 빠르게 캡니다. 천왕성의 껍질은 광맥마다 최초 한 번 깨며 갱신 시 복구됩니다.
해왕성은 막대가 가득 찬 뒤 E 채굴을 멈추면 자원 1개를 받으며 계속 누르고만 있어서는 획득하지 않습니다.
과열·방전·보호막 상태는 가까운 광맥 안내로 표시합니다. 적의 범위 공격은 경고 후 판정하며 같은 공격이 매 프레임 중복 피해를 주지 않습니다.
독액·추적탄은 비행 시간과 피격을 처리하고, 추적탄은 제한된 선회 속도와 수명을 가집니다.
상위 행성의 체력·산소 소모와 몬스터 피해도 증가합니다. 이 수치와 행성별 광맥 배치·채굴 규칙은 `biomes.py`에서 관리합니다.

새 에셋은 내장 ImageGen으로 제작했습니다.

- `asset/monsters_inner.png/json`: 지구·금성·화성의 걷기 4프레임 + 공격 4프레임씩.
- `asset/monsters_middle.png/json`: 수성·목성·토성의 이동·공격 프레임.
- `asset/monsters_outer.png/json`: 천왕성·해왕성·태양의 이동·공격 프레임.
- `asset/explore_ore_cracked.png/json`: 원본 광맥 시트를 참조해 편집한 자원 5종 × 고갈 3단계의 폭발 광맥.
- 최종 생성·편집 프롬프트 전체: `asset/biome_asset_prompts.json`.

기존 경제 시뮬레이션 보고서는 이 행성별 채굴·전투 개편 이전 기록이며 현재 탐사 난이도의 플레이 테스트 결과로 간주하지 않습니다.


## +5 강화 체계의 권장 탐사 장비

| 행성 | 권장 등급·강화 | 몬스터 처치 타격 수 | 적 공격 1회 피해 | 산소 용량 / 체류 기준 시간 |
| --- | --- | --- | --- | --- |
| 지구 | 1단계 +0 | 3회 | 10.0 | 100 / 100.0초 |
| 금성 | 2단계 +0 | 3회 | 12.58 | 125 / 115.7초 |
| 화성 | 2단계 +0 | 3회 | 12.58 | 125 / 115.7초 |
| 수성 | 2단계 +0 | 4회 | 15.54 | 125 / 99.2초 |
| 목성 | 3단계 +0 | 3회 | 12.5 | 150 / 113.1초 |
| 토성 | 3단계 +0 | 4회 | 14.5 | 150 / 101.2초 |
| 천왕성 | 3단계 +3 | 3회 | 9.9 | 200 / 142.0초 |
| 해왕성 | 3단계 +3 | 3회 | 11.1 | 200 / 130.2초 |
| 태양 | 4단계 +3 | 3회 | 5.4 | 250 / 160.3초 |

이 표는 +0 초급·중급·에픽, 에픽 +3, 개인 최상급 +3을 기준으로 합니다.
타격 수는 드릴 공격 1회가 한 몬스터에 맞았을 때이며 여러 몬스터가 동시에 공격하면 피해는 누적됩니다.
산소 기준 시간은 피해·귀환 동선·채굴 중단을 제외한 정적 수치입니다. 전투·채굴·회피 경계는 자동 테스트로 확인했으며 사람의 전체 플레이 테스트 결과는 아닙니다.
태양 정령은 피해 30, 공격 간격 3.2초로 조정해 개인 장비 +3에서 1회 약 5.4 피해를 받습니다.
기준 수치와 검증 결과는 `gear_balance.py`와 `tools/gear_balance_report.json`에 있습니다.

공격 범위의 직접 그린 원·부채꼴 선은 제거했습니다.
GitHub의 [PixelFX](https://github.com/patch-gg/pixelfx) MIT 효과를 투명 스프라이트로 내보내 번개 충전·낙뢰·화염·얼음·회전 베기·충격 이펙트로 표시합니다.
태양 공격은 작은 불꽃이 모이는 예고 뒤 여러 화염 기둥이 솟으며 큰 범위 원을 표시하지 않습니다.
피해 판정 크기는 로직에 유지하되 화면에 단순 도형으로 그리지 않습니다.
출처·라이선스·내보내기 목록은 `asset/pixelfx/NOTICE.md`와 `asset/pixelfx/LICENSE`에 보존합니다.


## 미니언 장비와 조기 귀환 밸런스

미니언도 플레이어와 같은 행성별 적정 성능을 사용합니다. 파견 자체는 제한하지 않습니다.

| 행성 | 드릴·우주복·산소 장치 각각의 완주 기준 |
| --- | --- |
| 지구 | 1단계 +0 |
| 금성·화성·수성 | 2단계 +0 |
| 목성·토성 | 3단계 +0 |
| 천왕성·해왕성 | 3단계 +3 |
| 태양 | 4단계 +3 |

하위 등급 +3 = 다음 등급 +0은 파견의 생존·채집 계산에도 동일하게 적용합니다.
드릴 채굴 성능, 우주복 방어 성능, 산소량/소모율을 각각 해당 행성의 기준과 비교합니다.
가장 부족한 부위의 충족 비율을 제곱한 만큼만 계획된 채집 시간을 버틸 수 있으며, 귀환용 산소도 남깁니다.
한 부위만 높은 장비를 주어 다른 부위의 부족을 무시할 수 없습니다.
장비 3종 중 빠진 부위가 있으면 채집은 하지 못하고 귀환합니다.

- 태양에 세 부위 모두 초급 +0: 약 2초 뒤 조기 귀환, 일반 자원 0개, 희귀 보상 없음.
- 태양에 세 부위 모두 에픽 +0: 종류별 일반 자원 1개만 회수, 조기 귀환, 희귀 보상 없음.
- 태양에 세 부위 모두 개인 최상급 +3: 정상 완주, 종류별 일반 자원 10개, 기존 7% 코어 발견 기회.

수확은 실제 채집 시간의 비율로 계산하고 소수 개수는 버립니다. 이미 조기 귀환한 파견은 긴 시간이 지나도 완주 수확으로 증가하지 않습니다.
미니언과 착용 장비는 잃지 않으며, 귀환 후 빈손이더라도 그대로 돌아옵니다.
조기 귀환 전 직접 귀환을 요청할 수 있고 이때는 더 이른 시각까지의 채집물만 가져옵니다.
파견 선택창에서 완주 기준·부족 부위·강화 단계·예상 수확·완주/조기 귀환을 확인합니다.
이동 중에는 조기 귀환 상태를, 복귀 후 미니언 창에서는 최근 귀환 사유와 총 회수량을 표시합니다.
예상 수치 표는 `tools/minion_balance_report.json`에 있습니다.
기존 무장비 미니언이 정상 채집하던 경제 시뮬레이션 기록은 이 규칙 변경 이전 결과입니다.
