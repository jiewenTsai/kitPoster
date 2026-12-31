// 空白純淨模式三欄範例（通用示範圓徽章 ＋ 100% 虛構模擬示範資料）
// Compile: .\tools\render.ps1 examples\zh_3col.typ -PreviewPng

#import "/typst/sciposter.typ": *

#show: sciposter.with(
  title: [每日午間散步與虛構研究生寫作專注軌跡之縱貫模擬],
  authors: ("林小圓¹", "陳大方²", "張思遠³"),
  institute: (
    "¹福爾摩沙虛構大學量化研究學系",
    "²北島虛構學院測量與評量中心",
    "³南灣虛構大學方法學研究所",
  ),
  email: "xiaoyuan.lin@example.org",

  // 通用示範圓徽章（換成自有圖片：circle-badge(height: 44mm)[#image("your-logo.svg", height: 42mm)]）
  left-logo: demo-lab-logo(),
  right-logo: demo-univ-logo(),

  takeaways: (
    [*五學期差距擴大*：每日散步組第 5 學期領先低頻組達 #metric[+1.25 _SD_]（波次 _z_；模擬 #box[_N_ = 2,164]）。],
    [*斜率最強預測因子*：控制資源、作息與組別，每日散步斜率 #metric[_b_ = 0.28#super[\*\*\*]]（均增 +0.32 _SD_/學期）。],
    [*低資源組顯著補償*：低資源組獲額外 #metric[_b_ = 0.12#super[\*]] 補償增益，每日散步下成長幾近追平。],
  ),

  author-qrs: (
    (url: "https://example.org/orcid-demo", label: [ORCID]),
    (url: "https://example.org/lab-demo", label: [研究室網站]),
  ),
  qr-url: "https://example.org/poster-demo",
  qr-label: [掃描下載示範海報 \ 與模擬分析程式],
  conference: [2026 國際虛構研究方法論壇 #box[（GFMF 2026）]],

  paper: "a0",
  orientation: "portrait",
  columns: 3,
  lang: "zh",
  body-size: 32pt,
  preset: "kit",
  bg-theme: "clean",  // "clean" | "wave" | "grid" | "split" | "kit"
)

// ==================== 第一欄：背景、問題與方法 ====================
= 研究背景與問題

- *寫作專注落差於早期學期浮現*：在虛構模擬情境中，不同研究資源組別之專注差距自第 2 學期即開始擴大，規律午間散步可提供注意力恢復與思路重整（Chen & Lin, 2025；#box[Chang et al., 2023]；Pan & Tsai, 2021）。
- *既有模擬設計兩大缺口*：過去示範多採單一波次與原始總分，難以拆解起始水準與跨學期斜率，亦易混淆真實成長與跨波題項難度位移（Ho, 2019）。

#poster-box(title: [三項示範研究問題（虛構模擬範例）])[
  - *RQ1*：第 1–5 學期寫作專注相對軌跡是否因散步頻率分化？
  - *RQ2*：控制資源、作息與組別後，每日散步對斜率之淨關聯為何？
  - *RQ3*：每日散步對低研究資源組是否具收斂式補償關聯？
]

= 模擬設計與心理計量流程

*虛構樣本與變項*：採五波次追蹤模擬資料（第 1–5 學期，有效模擬樣本 #box[_N_ = 2,164]，保留率 87.3%；#box[林小圓]、#box[陳大方]，2024）。所有數字皆為排版示範用虛構資料。
- *依變項（$Y_(i t)$）*：虛構寫作專注量表經 14 題共同錨題跨波鏈結之能力分數（分離信度 .86–.92），依第 1 學期全體標準化為基線 _z_ 分數（見式 1–2）。
- *散步頻率（第 1–2 學期平均）*：每日（#box[_n_ = 542]）、每週 2–4 次（#box[_n_ = 896]）、每週 < 1 次（#box[_n_ = 726]，參照組）。
- *資源與共變項*：低資源組（後三分位）、共用研究室型態與組別指標；缺失採 FIML 全訊息估計。

#poster-box(title: [三步驟縱貫模擬流程（R 範例：`simirt` + `simsem`；Su, 2020）])[
  #step-row(
    ("1", [跨波鏈結], [14 錨題同時校準（Ho, 2019）；漂移 < 0.25]),
    ("2", [能力計分], [轉為第 1 學期基線標準化 _z_ 分數]),
    ("3", [條件 LGCM], [FIML 估計；檢驗散步 × 低資源調節]),
  )
]

#poster-box(
  title: [模型設定：部分計分模式與條件成長模型],
  note: [註：PCM 定義 $sum_(h=0)^0 (theta_(i t) - delta_(j h)) equiv 0$；時間負載 $lambda_t in {0, 0.5, 1, 2, 3}$；錨題漂移 < 0.25 logits（排版展示用虛構模型）。],
)[
  $ P(X_(i j t) = k | theta_(i t)) = (exp sum_(h=0)^k (theta_(i t) - delta_(j h))) / (sum_(r=0)^(m_j) exp sum_(h=0)^r (theta_(i t) - delta_(j h))) $
  $ Y_(i t) = alpha_i + lambda_t beta_i + epsilon_(i t), quad vec(alpha_i, beta_i) = vec(mu_alpha, mu_beta) + Gamma bold(x)_i + vec(zeta_(alpha i), zeta_(beta i)) $
]

#colbreak()

// ==================== 第二欄：模擬實證結果 ====================
= 寫作專注軌跡分化（RQ1）

- *第 2 學期起快速分化*：第 1 學期三組相對差距僅 0.15 _SD_，隨後逐期拉開（第 3 學期 0.68 _SD_、第 4 學期 1.00 _SD_）。
- *第 5 學期大幅領先*：每日散步組（_M_ = +0.63）領先低頻組（_M_ = −0.62）達 *1.25 _SD_*，每週 2–4 次組居中（_M_ = +0.12；見圖 1），呈現明確劑量反應。

#poster-box(
  title: [圖 1：各午間散步組別 #box[第 1–5 學期]寫作專注相對軌跡],
  note: [註：縱軸為跨波等化之各波常模相對 _z_ 分數（各波加權全體 _M_ = 0）；陰影為 95% 信賴區間（虛構模擬資料）。],
)[
  #image("/figures/fig_traj_zh.svg", width: 99%)
]

= 條件潛在成長曲線結果（RQ2）

*模型配適優良*：$chi^2(31) = 112.4$（#box[_p_ < .001]）、CFI = .982、TLI = .976、RMSEA = .035（90% CI [.028, .042]）、SRMR = .029。控制資源、作息與組別後，*每日散步為成長斜率最強預測因子（#box[_b_ = 0.28], #box[_p_ < .001]；全體加權均增 +0.32 _SD_/學期）*。

#poster-box(
  title: [表 1：條件 LGCM 未標準化估計值（虛構 #box[_N_ = 2,164]）],
  note: [註：依變項依第 1 學期標準化，斜率單位為每學期基線 _SD_；參照組基準斜率 = 0.22（低頻、中高資源、日間作息與甲組），斜率 $R^2_beta = .26$。#box[\* _p_ < .05]、#box[\*\*\* _p_ < .001]。],
)[
  #table(
    columns: (2.2fr, auto, auto, auto),
    align: (left, right, right, right),
    [預測變項], [#sig-head[截距 _b_]], [#sig-head[斜率 _b_]], [斜率 95% CI],
    [每日散步（高頻）], [#sig("0.14*")], [#sig("0.28***")], [[0.22, 0.34]],
    [每週 2–4 次], [#sig("0.08")], [#sig("0.14***")], [[0.08, 0.20]],
    [低研究資源], [#sig("−0.21***")], [#sig("−0.14***")], [[−0.20, −0.08]],
    [共用研究室], [#sig("0.03")], [#sig("0.06")], [[−0.01, 0.13]],
    [組別指標（乙組）], [#sig("−0.09*")], [#sig("−0.05")], [[−0.11, 0.01]],
    [中頻 × 低資源], [#sig("0.02")], [#sig("0.05")], [[−0.04, 0.14]],
    [每日 × 低資源], [#sig("0.04")], [#sig("0.12*")], [[0.02, 0.22]],
  )
]

*穩健性與實質意義*：
- *計量穩健性*：未等化原始總分低估約 14% 每日散步斜率（_b_ = 0.24, #box[_p_ < .001]）；潛在基底模式、信度校正與群聚 SE（變動 < 0.01）皆維持一致結論。
- *實質幅度*：第 5 學期調整後加權領先達 +1.11 基線 _SD_，相當於由中位數躍升約 37 個百分等級。

#colbreak()

// ==================== 第三欄：補償機制、建議與虛構文獻 ====================
= 低資源組補償關聯（RQ3）

- *收斂式補償而非差距擴大*：低頻散步下，低資源組每學期成長落後中高資源組 0.14 _SD_/學期（0.08 vs. 0.22, #box[_p_ < .001]），呼應日常節律中介資源落差之假說（Kuo, 2022）。
- *每日散步幾近追平*：低資源組獲 +0.40 _SD_/學期增益（0.28 + 0.12），每學期成長達 0.48（對照中高資源 0.50；見圖 2），支持補償假說。

#poster-box(
  title: [圖 2：午間散步與研究資源對每學期專注斜率之調節],
  note: [註：誤差棒為 95% 信賴區間；固定於參照水準，各點斜率與表 1 完全對應（基準斜率 0.22；虛構資料）。],
)[
  #image("/figures/fig_inter_zh.svg", width: 95%)
]

= 實務建議與示範聲明

#poster-box(title: [三項虛構校園推行建議])[
  1. *新生導航週*：規劃 15 分鐘校園步行地圖並推廣午間離座休息（Chen & Lin, 2025）。
  2. *研究室步行社*：鼓勵跨實驗室午間結伴散步，建立每日節律（Pan & Tsai, 2021）。
  3. *寫作工作坊結合*：將短暫步行納入論文寫作營日程，放大低資源組增益（Pan & Tsai, 2021）。
]

*示範聲明與限制*：本海報所有數據、圖表、作者與參考文獻皆為 `kitPoster` 排版示範用虛構資料；實際使用時請直接替換為您的真實研究內容與引用文獻。

#references[
  林小圓、陳大方（2024）。虛構縱貫資料庫建置與模擬應用示範。*虛構心理計量學報*，*18*(2)，1–24。

  Chang, S. Y., Wu, M. L., & Lee, P. K. (2023). Resource gaps in simulated academic productivity across semesters. _Imaginary Behavioral Science_, _9_(4), 102–118.

  Chen, D. F., & Lin, H. Y. (2025). Daily walking routines and simulated writing stamina in graduate cohorts. _Journal of Fictional Educational Methods_, _14_(1), 33–49.

  Ho, C. H. (2019). A partial-credit linking framework for multi-wave synthetic scales. _Fictional Psychometrika_, _41_(2), 88–105.

  Kuo, T. W. (2022). Environmental pacing and sustained attention: A synthetic longitudinal demonstration. _Quarterly Review of Synthetic Studies_, _27_(3), 210–229.

  Pan, R. J., & Tsai, Y. C. (2021). To walk or not to walk: A synthetic meta-analysis of midday breaks. _Review of Imaginary Psychology_, _35_(1), 55–78.

  Su, W. L. (2020). simsem: A fictional R package for longitudinal growth curve simulation. _Journal of Synthetic Statistical Software_, _22_(5), 1–28.
]
