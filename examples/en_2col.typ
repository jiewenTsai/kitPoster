// English 2-Column A0 Poster Example — Blank Mode (`bg-theme: "clean",  // "clean" | "wave" | "grid" | "split" | "kit"`, 100% synthetic demo data)
// Compile: .\tools\render.ps1 examples\en_2col.typ -PreviewPng

#import "/typst/sciposter.typ": *

#show: sciposter.with(
  title: [Longitudinal Associations Between Daily Campus Walks and Simulated Graduate Writing Focus],
  authors: ("Hsiao-Yuan Lin¹", "Da-Fang Chen²", "Szu-Yuan Chang³"),
  institute: (
    "¹Dept. of Quantitative Studies, Formosa Fictional University",
    "²Center for Measurement & Assessment, North Island Fictional College",
    "³Graduate Institute of Methodology, South Bay Fictional University",
  ),
  email: "xiaoyuan.lin@example.org",

  left-logo: demo-lab-logo(),
  right-logo: demo-univ-logo(),

  takeaways: (
    [*Term-5 advantage:* Daily walkers lead low-frequency peers by #metric[+1.25 _SD_] (wave _z_; synthetic #box[_N_ = 2,164]).],
    [*Top slope predictor:* Net of resources, schedule, and track, daily walks predict #metric[_b_ = 0.28#super[\*\*\*]] (+0.32 _SD_/term).],
    [*Low-resource compensation:* Low-resource students gain #metric[_b_ = 0.12#super[\*]] extra, nearly closing the resource gap.],
  ),

  author-qrs: (
    (url: "https://example.org/orcid-demo", label: [ORCID]),
    (url: "https://example.org/lab-demo", label: [Lab Page]),
  ),
  qr-url: "https://example.org/poster-demo",
  qr-label: [Scan for Demo PDF \ & Synthetic Code],
  conference: [2026 Global Fictional Methods Forum \ (GFMF 2026)],

  paper: "a0",
  orientation: "portrait",
  columns: 2,
  lang: "en",
  body-size: 32pt,
  preset: "kit",
  bg-theme: "clean",  // "clean" | "wave" | "grid" | "split" | "kit"
)

// ==================== Column 1: Background, Methods & Diverging Trajectories ====================
= Background & Research Questions

- *Focus disparities emerge early.* In this synthetic cohort, resource-linked writing focus gaps appear by Term 2; midday walks offer restorative pacing (Chen & Lin, 2025; #box[Chang et al., 2023]\; Pan & Tsai, 2021).
- *Methodological gap.* Prior demos used raw sum scores, confounding baseline levels with growth slopes and item shifts (Ho, 2019).

#poster-box(title: [Synthetic Research Questions])[
  - *RQ1 (Trajectories):* Do focus trajectories diverge across walking groups (Terms 1–5)?
  - *RQ2 (Net Slope):* Net of covariates, how strongly do daily walks predict slope?
  - *RQ3 (Compensation):* Do daily walks narrow resource gaps in term growth?
]

= Data & Psychometric Pipeline

*Synthetic Sample & Measures.* Five simulated waves (Terms 1–5; #box[_N_ = 2,164]\; 87.3% retention; Lin & Chen, 2024). Focus is linked via 14 anchor items (reliability .86–.92) to Term 1 _z_-scores; walking averages Terms 1–2 (Daily #box[_n_ = 542], 2–4/wk #box[_n_ = 896], < 1/wk #box[_n_ = 726]), adjusting for resources, lab type, and track via FIML.

#poster-box(title: [Three-Step Longitudinal Pipeline (R Demo: `simirt` + `simsem`; Su, 2020)])[
  #step-row(
    ("1", [Anchor Linking], [14 anchors calibrated jointly (Ho, 2019); drift < 0.25 logits]),
    ("2", [Latent Scoring], [Equated scores on Term 1 baseline _z_-metric]),
    ("3", [Cond. LGCM], [FIML with Walk × Low-Resource moderation]),
  )
]

#poster-box(
  title: [Partial Credit & Conditional LGCM Specification],
  note: [_Note._ PCM defines $sum_(h=0)^0 (theta_(i t) - delta_(j h)) equiv 0$; time loadings $lambda_t in {0, 0.5, 1, 2, 3}$; anchor drift < 0.25 logits.],
)[
  $ P(X_(i j t) = k | theta_(i t)) = (exp sum_(h=0)^k (theta_(i t) - delta_(j h))) / (sum_(r=0)^(m_j) exp sum_(h=0)^r (theta_(i t) - delta_(j h))) $
  $ Y_(i t) = alpha_i + lambda_t beta_i + epsilon_(i t), quad vec(alpha_i, beta_i) = vec(mu_alpha, mu_beta) + Gamma bold(x)_i + vec(zeta_(alpha i), zeta_(beta i)) $
]

= Diverging Trajectories (RQ1)

Groups differ by only 0.15 _SD_ at Term 1, then fan out rapidly; by Term 5, Daily walkers (_M_ = +0.63) lead Low-frequency peers (_M_ = −0.62) by *1.25 _SD_* (2–4/wk _M_ = +0.12; Figure 1).

#poster-box(
  title: [Figure 1: Relative Writing Focus Trajectories (Terms 1–5)],
  note: [_Note._ Wave-standardized _z_-scores (weighted wave _M_ = 0); shaded bands show 95% CIs (synthetic data).],
)[
  #image("/figures/fig_traj_en.svg", width: 56%)
]

#colbreak()

// ==================== Column 2: Growth Model, Compensation, Suggestions & References ====================
= Growth Curve Model (RQ2)

*Excellent model fit:* $chi^2(31) = 112.4$ (#box[_p_ < .001]), CFI = .982, TLI = .976, RMSEA = .035, SRMR = .029. Net of covariates, *daily walking is the top slope predictor (#box[_b_ = 0.28], #box[_p_ < .001]\; +0.32 _SD_/term)*.

#poster-box(
  title: [Table 1: Conditional LGCM Unstandardized Estimates (Synthetic #box[_N_ = 2,164])],
  note: [_Note._ Baseline _SD_/term. Ref. slope = 0.22 (Low walk, Mid/High resources, Solo desk, Track A); $R^2_beta = .26$. #box[\* _p_ < .05], #box[\*\*\* _p_ < .001].],
)[
  #table(
    columns: (2.2fr, auto, auto, auto),
    align: (left, right, right, right),
    [Predictor], [#sig-head[Int. _b_]], [#sig-head[Slope _b_]], [Slope 95% CI],
    [Daily Walk], [#sig("0.14*")], [#sig("0.28***")], [[0.22, 0.34]],
    [2–4/wk Walk], [#sig("0.08")], [#sig("0.14***")], [[0.08, 0.20]],
    [Low Resources], [#sig("−0.21***")], [#sig("−0.14***")], [[−0.20, −0.08]],
    [Shared Lab], [#sig("0.03")], [#sig("0.06")], [[−0.01, 0.13]],
    [Track B], [#sig("−0.09*")], [#sig("−0.05")], [[−0.11, 0.01]],
    [2–4/wk × Low], [#sig("0.02")], [#sig("0.05")], [[−0.04, 0.14]],
    [Daily × Low], [#sig("0.04")], [#sig("0.12*")], [[0.02, 0.22]],
  )
]

*Robustness & Magnitude:* Unlinked totals attenuated the daily slope by 14% (_b_ = 0.24); latent-basis, reliability, and clustered SE checks held unchanged. Term-5 marginal gain is +1.11 _SD_ (+37 PR).

= Resource Compensation (RQ3)

Under low walking, Low-resource students trail peers by 0.14 _SD_/term (0.08 vs. 0.22, #box[_p_ < .001]\; Kuo, 2022); daily walks yield +0.40 _SD_/term gain, reaching 0.48 vs. 0.50 (Figure 2).

#poster-box(
  title: [Figure 2: Moderation of Term Growth Slope by Walking & Resources],
  note: [_Note._ Error bars show 95% CIs at reference levels; slopes match Table 1 (ref. = 0.22; synthetic).],
)[
  #image("/figures/fig_inter_en.svg", width: 41%)
]

= Implications & Demo Notice

#poster-box(title: [Fictional Campus Practice Suggestions])[
  1. *Orientation:* Share 15-min walking maps (Chen & Lin, 2025).
  2. *Walk clubs:* Build cross-lab daily walk routines (Pan & Tsai, 2021).
  3. *Bootcamps:* Embed short walk breaks in retreats (Pan & Tsai, 2021).
]

*Demo Notice:* All numbers, figures, authors, and citations are 100% fictional `kitPoster` placeholders.

#references[
  #grid(
    columns: (1fr, 1fr),
    gutter: 7mm,
    [
      Chang, S. Y., Wu, M. L., & Lee, P. K. (2023). Resource gaps in simulated academic productivity across semesters. _Imaginary Behavioral Science_, _9_(4), 102–118.

      Chen, D. F., & Lin, H. Y. (2025). Daily walking routines and simulated writing stamina in graduate cohorts. _Journal of Fictional Educational Methods_, _14_(1), 33–49.

      Ho, C. H. (2019). A partial-credit linking framework for multi-wave synthetic scales. _Fictional Psychometrika_, _41_(2), 88–105.

      Kuo, T. W. (2022). Environmental pacing and sustained attention: A synthetic longitudinal demonstration. _Quarterly Review of Synthetic Studies_, _27_(3), 210–229.
    ],
    [
      Lin, H. Y., & Chen, D. F. (2024). [Building and applying a synthetic longitudinal database]. _Journal of Fictional Psychometrics_, _18_(2), 1–24.

      Pan, R. J., & Tsai, Y. C. (2021). To walk or not to walk: A synthetic meta-analysis of midday breaks. _Review of Imaginary Psychology_, _35_(1), 55–78.

      Su, W. L. (2020). simsem: A fictional R package for longitudinal growth curve simulation. _Journal of Synthetic Statistical Software_, _22_(5), 1–28.
    ],
  )
]
