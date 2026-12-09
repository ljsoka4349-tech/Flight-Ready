// 사고사례 콘텐츠 데이터
// 문항·해설은 '객실 사고사례 훈련 앱 화면 기획서 #01'을 따른다.
// 정지 시점(pauseAt)과 복습 시작 지점(reviewFrom)은 영상(tools/render_*_doc.py) 장면 타이밍 기준(초).
window.FR_CASES = [
  {
    id: "case01",
    no: "#01",
    title: "착륙 충돌 후 비상탈출",
    titleEn: "Cabin Accident Case #01",
    subtitle: "2013. 7. 6 · B777-200ER · 샌프란시스코 28L",
    duration: 95,
    videos: {
      portrait: "media/oz214_9x16.mp4",
      landscape: "media/oz214_16x9.mp4",
    },
    poster: "media/oz214_poster.jpg",
    posters: {
      portrait: "media/oz214_poster_9x16.jpg",
      landscape: "media/oz214_poster.jpg",
    },
    impactAt: 26.4, // 충돌 순간 (진동 효과)
    quizzes: [
      {
        id: "q1",
        pauseAt: 22.5,
        reviewFrom: 16,
        topic: "이상 징후 감지",
        question:
          "착륙 직전, 창밖 수면이 비정상적으로 가깝고 엔진 소리가 갑자기 커졌습니다. 점프시트에 앉은 승무원이 즉시 해야 할 행동은?",
        options: [
          "일어나서 조종실에 인터폰으로 상황을 묻는다",
          '자신의 Brace 자세를 취하고, 충격이 임박하면 승객에게 "머리 숙여! 자세 낮춰!"를 외친다',
          "승객이 놀라지 않도록 기내방송으로 안심시킨다",
          "착륙 후 바로 탈출할 수 있도록 출구 핸들을 잡는다",
        ],
        answer: 1,
        explanation:
          "착륙 직전에는 자리를 뜨면 안 됩니다. 승무원 본인이 다치면 이후 탈출을 지휘할 사람이 없으므로, 먼저 하네스를 조이고 Brace 자세를 취한 뒤 충격 구령으로 승객을 보호합니다.",
        wrong: {
          0: "이동 중 충격을 받으면 승무원이 가장 먼저 다칩니다.",
          2: "방송할 시간이 없으며 충격 대비가 우선입니다.",
          3: "기체가 완전히 멈추기 전에 출구를 조작하면 안 됩니다.",
        },
      },
      {
        id: "q2",
        pauseAt: 40,
        reviewFrom: 34,
        topic: "탈출 개시 판단",
        question:
          "기체가 멈췄고 조종실은 아직 '좌석에서 대기'를 지시한 상태입니다. 그런데 담당 출구 창밖에 연기와 불꽃이 보입니다. 가장 적절한 행동은?",
        options: [
          "조종실 지시가 우선이므로 다음 지시가 있을 때까지 기다린다",
          "즉시 그 출구를 열고 승객을 탈출시킨다",
          "즉시 조종실에 화재를 보고하고, 생명이 위험한 상황이면 화재 반대편의 안전한 출구로 탈출을 개시한다",
          "소화기를 들고 밖으로 나가 불을 끈다",
        ],
        answer: 2,
        explanation:
          "조종실은 외부 상황을 다 볼 수 없습니다. 객실에서 화재·연기·심한 기체 손상을 확인하면 즉시 보고해야 하며, 생명을 위협하는 상황에서는 객실승무원 판단으로 탈출을 개시할 수 있습니다. 이때 화재가 있는 쪽 출구는 사용하지 않습니다.",
        wrong: {
          0: "실제 사고에서도 탈출 개시가 약 90초 늦어졌습니다.",
          1: "화재 쪽 출구를 열면 연기와 불이 기내로 들어옵니다.",
          3: "외부 화재 진압은 승무원의 역할이 아닙니다.",
        },
      },
      {
        id: "q3",
        pauseAt: 48.5,
        reviewFrom: 44,
        topic: "사용 불가 출구",
        question:
          "탈출 중 담당 출구의 슬라이드가 기내 쪽으로 펼쳐져 출구를 쓸 수 없게 되었습니다. 승무원의 올바른 조치는?",
        options: [
          "슬라이드를 치울 때까지 승객을 그 자리에 대기시킨다",
          '출구 앞을 몸으로 막고 "이쪽 출구 사용 불가! 저쪽으로!"를 외치며 승객을 다른 출구로 유도한다',
          "승객에게 슬라이드 위로 넘어가도록 안내한다",
          "다른 승무원이 올 때까지 출구 위치를 떠나지 않고 기다린다",
        ],
        answer: 1,
        explanation:
          "사용할 수 없는 출구는 즉시 차단(Block)하고, 큰 구령과 팔 동작으로 가장 가까운 사용 가능 출구로 재유도(Redirect)합니다. 출구 하나에 매달리는 1초가 전체 탈출 시간을 늘립니다.",
        wrong: {
          0: "대기는 탈출 지연과 혼잡을 키웁니다.",
          2: "팽창한 슬라이드를 넘다가 승객이 끼이거나 넘어질 수 있습니다.",
          3: "승객 흐름을 먼저 돌려야 합니다.",
        },
      },
    ],
    lessons: [
      {
        ko: "좌석벨트 점검은 형식이 아니다 — 사망자 3명 중 2명은 벨트를 매지 않은 승객이었다",
        en: "Seatbelt checks are not a formality — 2 of the 3 fatalities were unbelted passengers.",
      },
      {
        ko: "승무원 본인의 착석과 Brace 자세가 먼저다",
        en: "Your own seated, braced position comes first.",
      },
      {
        ko: "외부 상황(화재·연기)은 즉시 조종실에 보고한다",
        en: "Report fire or smoke outside to the flight deck immediately.",
      },
      {
        ko: "출구 상황을 판단하고, 막힌 출구는 막고 다른 곳으로 유도한다",
        en: "Assess each exit; block an unusable one and redirect passengers.",
      },
    ],
    commands: {
      text: "벨트 풀어! 짐 버려! 나와!",
      en: "Release seatbelt! Leave everything! Come this way!",
    },
  },
  {
    // 사례 #02 · 사실 근거: JTSB 중간보고서(2024. 12. 25, JA722A·JA13XJ)
    // 타이밍은 tools/render_jl516_doc.py(다큐 재연 톤) 장면 기준(초). 최종보고서가 나오면 수치를 다시 확인할 것.
    id: "case02",
    no: "#02",
    title: "통신 두절 속 비상탈출",
    titleEn: "Cabin Accident Case #02",
    subtitle: "2024. 1. 2 · A350-900 · 도쿄 하네다 C활주로(34R)",
    duration: 89,
    videos: {
      portrait: "media/jl516_9x16.mp4",
      landscape: "media/jl516_16x9.mp4",
    },
    poster: "media/jl516_poster.jpg",
    posters: {
      portrait: "media/jl516_poster_9x16.jpg",
      landscape: "media/jl516_poster.jpg",
    },
    impactAt: 12.6, // 충돌 순간 (진동 효과)
    quizzes: [
      {
        id: "q1",
        pauseAt: 25,
        reviewFrom: 20,
        topic: "통신 두절",
        question:
          "기체가 멈췄습니다. 인터폰도 기내방송도 작동하지 않아 조종실·앞쪽 승무원과 연락이 끊겼습니다. 후방 출구 담당 승무원이 가장 먼저 할 일은?",
        options: [
          "연결될 때까지 인터폰을 계속 눌러 조종실을 호출한다",
          "가까운 승무원과 육성으로 상황을 주고받고, 각자 담당 출구 창밖을 확인한다",
          "출구를 떠나 앞쪽 조종실까지 직접 가서 지시를 받아 온다",
          "지시가 올 때까지 좌석에서 승객 진정에만 집중한다",
        ],
        answer: 1,
        explanation:
          "고장 난 장비에 매달리는 동안 판단에 필요한 정보는 하나도 늘지 않습니다. 516편 후방 승무원들은 서로 소리쳐 정보를 주고받았습니다. 조종실은 객실 밖 화재를 볼 수 없으므로, 창밖을 확인하는 객실승무원이 판단의 출발점입니다.",
        wrong: {
          0: "고장 난 장비를 붙잡고 있으면 출구 확인이 늦어집니다.",
          2: "담당 출구를 비우면 그 사이 승객이 위험한 문을 열 수 있습니다.",
          3: "승객 진정은 필요하지만 아무도 상황을 확인하지 않게 됩니다.",
        },
      },
      {
        id: "q2",
        pauseAt: 34.5,
        reviewFrom: 30,
        topic: "열 수 없는 출구",
        question:
          '담당 출구 창밖에 불길이 보입니다. 승객들이 "문 열어요!"라고 외치며 출구로 몰려옵니다. 올바른 조치는?',
        options: [
          "승객이 강하게 요구하므로 문을 연다",
          "문을 조금만 열어 밖의 상황을 직접 확인한다",
          '문을 열지 않고 출구 앞을 지키며 "이 문 안 돼요! 앞으로!"를 외쳐 사용 가능한 출구로 유도한다',
          "조종실 지시가 올 때까지 판단을 미룬다",
        ],
        answer: 2,
        explanation:
          "516편에서는 L2·R2·L3·R3·R4 다섯 문의 승무원이 창밖 화재를 보고 문을 열지 않았고, 승객을 앞쪽 출구로 보냈습니다. 위험한 문은 열지 않는 것에서 끝나지 않고, 승객이 다가오지 못하게 지켜야 합니다.",
        wrong: {
          0: "승객의 압박은 판단 근거가 아닙니다. 불 쪽으로 승객을 내보내게 됩니다.",
          1: "외부 확인은 창으로 합니다. 한 번 연 문은 슬라이드가 펼쳐져 되돌릴 수 없습니다.",
          3: "지금은 지시가 올 수 없는 상황입니다. 창밖이 보이는 사람이 판단해야 합니다.",
        },
      },
      {
        id: "q3",
        pauseAt: 42.5,
        reviewFrom: 38,
        topic: "지시 없는 탈출 개시",
        question:
          "앞쪽과 연락이 끊긴 채 객실 연기가 짙어집니다. 담당 출구 창밖에 화재와 연료 누출이 없고 슬라이드를 펼칠 공간도 있습니다. 탈출 지시는 들리지 않습니다. 가장 적절한 행동은?",
        options: [
          "탈출 지시가 들릴 때까지 출구 앞에서 기다린다",
          "확인한 외부 조건을 근거로 스스로 판단해 출구를 열고 탈출을 시작한다",
          "출구를 비우고 앞쪽으로 가서 지시를 확인하고 돌아온다",
          "내 출구는 열지 않고 모든 승객을 앞쪽 출구로만 보낸다",
        ],
        answer: 1,
        explanation:
          "516편 L4 승무원은 기장의 지시를 듣지 못한 채 '화재 없음, 연료 누출 없음, 슬라이드 공간 확보'를 확인하고 기체 정지 약 7분 뒤 문을 열었습니다. 생명이 위험하고 출구가 안전하다면 객실승무원이 탈출을 개시할 수 있습니다. 개시 권한은 항공사마다 다르니 소속 기관 규정을 확인하세요.",
        wrong: {
          0: "명령 전달 장비가 모두 고장 나 지시가 오지 않을 수 있습니다. 그동안 연기는 짙어집니다.",
          2: "담당 출구를 비우면 돌아오는 길이 연기로 막힐 수 있습니다.",
          3: "앞쪽은 이미 붐비고, 뒤쪽 승객은 연기 속을 오래 지나야 합니다.",
        },
      },
    ],
    lessons: [
      {
        ko: "연락이 끊겨도 판단은 멈추지 않는다 — 가까운 승무원과 육성으로 정보를 나눈다",
        en: "Lost communication is no reason to stop deciding — share information with nearby crew by voice.",
      },
      {
        ko: "창밖 확인이 문을 여닫는 근거다 — 화재·연료·장애물·공간",
        en: "What you see outside decides whether a door opens — fire, fuel, obstacles, space.",
      },
      {
        ko: "위험한 문은 승객이 요구해도 열지 않고, 앞을 지키며 다른 출구로 유도한다",
        en: "Keep a dangerous door shut even under pressure; guard it and redirect passengers.",
      },
      {
        ko: "생명이 위험하고 출구가 안전하면 지시가 없어도 탈출을 개시한다 (소속 항공사 권한 규정 확인)",
        en: "If lives are at risk and the exit is safe, start the evacuation without an order (check your airline's authority rules).",
      },
    ],
    commands: {
      text: "짐 버려! 자세 낮춰! 이쪽으로 나와!",
      en: "Leave everything! Stay low! Come out this way!",
    },
  },
  {
    // 사례 #03 · 사실 근거: 항공철도사고조사위원회 예비보고서(2025. 3), 국과수 감정 결과(2025. 3. 14),
    // 국토교통부 보조배터리 기내 안전관리 표준안(2025. 3. 1). 승객 증언과 항공사 설명이 다른 부분은 해설에 둘 다 적었다.
    // 타이밍은 tools/render_bx391_doc.py(다큐 재연 톤) 장면 기준(초). 충돌 장면이 없으므로 impactAt(진동)은 두지 않는다.
    id: "case03",
    no: "#03",
    title: "기내 보조배터리 화재",
    titleEn: "Cabin Accident Case #03",
    subtitle: "2025. 1. 28 · A321-200 · 김해국제공항 계류장",
    duration: 98,
    videos: {
      portrait: "media/bx391_9x16.mp4",
      landscape: "media/bx391_16x9.mp4",
    },
    poster: "media/bx391_poster.jpg",
    posters: {
      portrait: "media/bx391_poster_9x16.jpg",
      landscape: "media/bx391_poster.jpg",
    },
    quizzes: [
      {
        id: "q1",
        pauseAt: 21.5,
        reviewFrom: 14,
        topic: "화재 징후 발견",
        question:
          "출발을 기다리는 중, 후방 선반에서 '타닥타닥' 소리가 나더니 선반 틈으로 연기가 새어 나옵니다. 근처 객실승무원이 가장 먼저 할 일은?",
        options: [
          "선반을 활짝 열고 연기가 나는 가방을 꺼낸다",
          "즉시 조종실과 동료 승무원에게 알리고, 소화기 등 화재 대응 장비를 챙긴다",
          "승객이 동요하지 않도록 아무에게도 알리지 않고 혼자 확인한다",
          "가까운 승객에게 소화기를 건네 먼저 쓰게 한다",
        ],
        answer: 1,
        explanation:
          "선반 속 '타닥' 소리와 연기는 리튬배터리 화재의 전형적인 신호입니다. 조종실은 객실 안을 볼 수 없으므로 즉시 보고하고, 동료와 함께 소화기 등 장비를 갖춰 대응합니다. 391편에서도 조종실에 '화장실 연기' 경고가 뜬 직후 객실승무원이 후방 화재를 기장에게 보고했습니다.",
        wrong: {
          0: "선반을 활짝 열면 산소가 들어가 불길이 커지고, 불붙은 가방을 옮기다 다칠 수 있습니다.",
          2: "정보를 숨기면 기장도 동료도 판단할 수 없습니다.",
          3: "화재 대응은 훈련받은 승무원의 몫입니다. 승객이 먼저 나서면 혼란이 커집니다.",
        },
      },
      {
        id: "q2",
        pauseAt: 32,
        reviewFrom: 26,
        topic: "진화냐 탈출이냐",
        question:
          "소화기를 들고 선반 앞에 왔지만 연기가 이미 자욱하고 선반에서 불똥이 떨어집니다. 선반 안은 보이지 않습니다. 기체는 지상 계류장에 있습니다. 가장 적절한 판단은?",
        options: [
          "선반을 활짝 열고 소화기를 다 쓸 때까지 분사한다",
          "진화를 고집하지 않고 즉시 기장에게 상황을 보고해 비상탈출을 준비한다",
          "연기 쪽 승객에게 자리에 앉아 기다리라고 한다",
          "불붙은 가방을 꺼내 화장실로 옮긴다",
        ],
        answer: 1,
        explanation:
          "초기에 발견했다면 장비를 갖춰 신속히 진화하는 것이 원칙이지만, 연기가 자욱해 불이 보이지 않을 만큼 번졌다면 진화보다 사람을 내보내는 것이 우선입니다. 지상에서는 탈출이 가장 빠른 생존 방법입니다. 391편 승무원도 소화기를 쓰지 않고 선반을 열지 않은 채 기장에게 보고했고, 기장은 유압·연료를 차단한 뒤 탈출을 지시했습니다(항공사 설명).",
        wrong: {
          0: "번진 리튬배터리 화재는 소화기로 쉽게 꺼지지 않고, 선반을 열면 불길이 커질 수 있습니다.",
          2: "연기 속에서 기다리게 하면 승객이 연기를 마십니다.",
          3: "불붙은 가방을 들고 이동하면 승무원과 승객 모두 위험합니다.",
        },
      },
      {
        id: "q3",
        pauseAt: 46,
        reviewFrom: 42,
        topic: "탈출 지휘",
        question:
          '탈출 지시가 내려졌습니다. 승객들이 "불이야!"를 외치며 일어나 통로로 몰리고, 기내방송은 나가지 않습니다. 객실승무원이 할 일은?',
        options: [
          "방송 장비가 될 때까지 승객을 자리에 앉혀 둔다",
          "가까운 승객부터 선반의 짐을 챙길 수 있게 돕는다",
          "담당 출구 밖을 확인해 열고, 큰 구령으로 화재 반대쪽 출구를 안내하며 비상구 좌석 승객에게 개방을 지시한다",
          "모든 승객을 화재가 난 후방 출구로 보낸다",
        ],
        answer: 2,
        explanation:
          "방송이 없을 때 승객이 따를 것은 승무원의 목소리와 몸짓입니다. 출구 밖을 확인해 열고, 짧고 큰 구령으로 안전한 출구를 가리키며, 비상구 좌석 승객에게 개방을 맡깁니다. 391편은 R1을 뺀 7개 출구에서 슬라이드로 탈출했습니다. 승객들은 기내방송이 없었고 승객이 비상구를 먼저 열었다고 말했고, 항공사는 대피가 긴박해 방송하지 못했으며 비상구는 승무원 요청에 따라 비상구 좌석 승객이 열었다고 설명했습니다.",
        wrong: {
          0: "탈출 지시가 내려진 뒤 기다리게 하면 연기 속에 승객을 붙잡아 두게 됩니다.",
          1: "짐을 챙기면 통로가 막히고 탈출이 늦어집니다.",
          3: "화재 쪽 출구로 몰면 승객이 불과 연기에 가까워집니다.",
        },
      },
    ],
    lessons: [
      {
        ko: "선반의 '타닥' 소리·타는 냄새·연기는 즉시 조종실과 동료에게 알린다",
        en: "Crackling, a burning smell or smoke from a bin: tell the flight deck and your crew at once.",
      },
      {
        ko: "초기라면 장비를 갖춰 신속히 진화하고, 연기가 자욱하면 진화를 고집하지 않는다",
        en: "Fight an early fire fast with the right equipment; once smoke takes over, stop and prepare to evacuate.",
      },
      {
        ko: "방송이 안 되면 큰 구령과 몸짓으로 화재 반대쪽 출구로 지휘한다",
        en: "With no PA, command by voice and gesture toward exits away from the fire.",
      },
      {
        ko: "예방은 탑승 전부터 — 보조배터리는 선반에 두지 않고 몸에 지니도록 안내한다",
        en: "Prevention starts at boarding — power banks stay with the passenger, never in the overhead bin.",
      },
    ],
    commands: {
      text: "짐 버려! 자세 낮춰! 저쪽으로 나와!",
      en: "Leave everything! Stay low! Go that way!",
    },
  },
];
