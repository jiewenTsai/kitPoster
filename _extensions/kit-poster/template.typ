// Quarto -> sciposter.typ standalone bridge (works via `quarto add` & `quarto use template`!)
#import "/_extensions/kit-poster/sciposter.typ": *

#let _resolve-logo(val, h) = {
  if val == "demo-lab" { demo-lab-logo(height: h) }
  else if val == "demo-univ" { demo-univ-logo(height: h) }
  else if val == "kit-bird" or val.ends-with("kit-bird-emblem.svg") or val.ends-with("kit-bird-badge.svg") { kit-bird-emblem(height: h) }
  else if val == "ntnu-red" or val.ends-with("ntnu-logo.svg") or val.ends-with("ntnu-badge-red.svg") { ntnu-logo(height: h, color: "red") }
  else if val == "ntnu-blue" or val.ends-with("ntnu-badge-blue.svg") { ntnu-logo(height: h, color: "blue") }
  else if val == "ntnu-classic" or val.ends-with("ntnu-badge-classic.svg") { ntnu-logo(height: h, color: "classic") }
  else {
    context {
      let sz = if h == auto { 44mm * poster-ctx.get().scale } else { h }
      circle-badge(height: sz)[#image(val, height: sz * 0.92)]
    }
  }
}

$if(highlighting-definitions)$
$highlighting-definitions$
$endif$
#let horizontalrule = line(length: 100%, stroke: 0.9pt + rgb("#d6d2c6"))
#let blockquote(body) = poster-box()[#body]
#set figure(supplement: none, numbering: none)

#show: sciposter.with(
$if(title)$
  title: [$title$],
$endif$
$if(author)$
  authors: [$for(author)$#box[$it$]$sep$#if "$lang$" == "en" [, ] else [、]$endfor$],
$endif$
$if(institute)$
  institute: [$for(institute)$$it$$sep$ \ $endfor$],
$endif$
$if(email)$
  email: "$email$",
$endif$
$if(left-logo)$
  left-logo: _resolve-logo("$left-logo$", $if(left-logo-height)$$left-logo-height$$else$auto$endif$),
$endif$
$if(right-logo)$
  right-logo: _resolve-logo("$right-logo$", $if(right-logo-height)$$right-logo-height$$else$auto$endif$),
$endif$
$if(takeaways)$
  takeaways: ($for(takeaways)$[$it$],$endfor$),
$endif$
$if(takeaways-label)$
  takeaways-label: [$takeaways-label$],
$endif$
$if(author-qrs)$
  author-qrs: ($for(author-qrs)$(url: "$it.url$", label: [$it.label$]),$endfor$),
$endif$
$if(author-qr-url)$
  author-qr-url: "$author-qr-url$",
$endif$
$if(author-qr-label)$
  author-qr-label: [$author-qr-label$],
$endif$
$if(qr-url)$
  qr-url: "$qr-url$",
$endif$
$if(qr-label)$
  qr-label: [$qr-label$],
$endif$
$if(conference)$
  conference: [$conference$],
$endif$
$if(foot-logo)$
  foot-logo: image("$foot-logo$", height: 22mm),
$endif$
$if(paper)$
  paper: "$paper$",
$endif$
$if(orientation)$
  orientation: "$orientation$",
$endif$
$if(columns)$
  columns: $columns$,
$endif$
$if(lang)$
  lang: "$lang$",
$endif$
$if(body-size)$
  body-size: $body-size$,
$endif$
$if(font)$
  font: "$font$",
$endif$
$if(preset)$
  preset: "$preset$",
$endif$
$if(bg-theme)$
  bg-theme: "$bg-theme$",
$endif$
$if(kit-bg)$
  kit-bg: $kit-bg$,
$endif$
)

$body$
