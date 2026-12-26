// Layout and small helpers. The text is in paper.typ, the numbers come from numbers.json, which
// scripts/paper_numbers.py writes from the results files.

#let numbers = json("numbers.json")
#let n(name) = numbers.facts.at(name).text
#let rows(name) = numbers.tables.at(name).rows

// A link to our code, or to one folder of it.
#let code(folder: none, words) = link(
  "https://" + n("repository") + if folder != none { "/tree/main/" + folder },
  words,
)

#let ink = rgb("#191919")
#let soft = rgb("#5a5a5a")
#let rule = 0.5pt + rgb("#8a8a8a")
#let hairline = 0.4pt + rgb("#d0d0d0")
#let body-size = 10pt
#let small-size = 8.6pt
#let wide = 1fr // a table column that takes the room that is left
#let half = 50%

// Where solving stops helping in the simple model: a T^(-p) = r a T^(-p) + c N^(-q), solved for T.
#let break-even = $T = ((1 - r) a \/ c)^(1 \/ p) N^(q \/ p)$

// A figure that a script drew. `words` describe it for people who cannot see it. With the place
// `auto` it moves to the top or the end of a page, so that no page stays half empty.
#let drawing(name, words, caption, width: 100%, place: auto) = figure(
  image("figures/" + name + ".svg", width: width, alt: words),
  caption: caption,
  placement: place,
)

// A table with a line above, below and under its head, and nothing else. With the place `auto` it
// moves like a drawing.
#let listing(columns, head, body, caption, align: left, place: none) = figure(
  kind: table,
  caption: caption,
  placement: place,
  text(size: small-size, table(
    columns: columns,
    align: align,
    stroke: none,
    inset: (x: 4pt, y: 2.7pt),
    table.hline(stroke: rule),
    table.header(..head.map(cell => strong(cell))),
    table.hline(stroke: rule),
    ..body,
    table.hline(stroke: rule),
  )),
)

// Two blocks side by side, such as a figure and a table.
#let beside(left, right, share: 47%) = grid(
  columns: (share, 1fr),
  column-gutter: 1.6em,
  align: top,
  left, right,
)

#let paper(
  title: "", subtitle: "", author: "", place: "", notice: [], abstract: [], body,
) = {
  set document(title: title + " " + subtitle, author: author, date: none)
  set page(
    paper: "us-letter",
    margin: (x: 1in, top: 0.75in, bottom: 0.75in),
    numbering: "1",
    number-align: center,
  )
  set text(font: "Libertinus Serif", size: body-size, fill: ink, lang: "en")
  set par(justify: true, leading: 0.52em, spacing: 0.75em)
  set heading(numbering: "1.1")
  show heading.where(level: 1): it => block(above: 1.2em, below: 0.65em, text(size: 12pt, it))
  show heading.where(level: 2): it => block(above: 1em, below: 0.6em, text(size: 10.4pt, it))
  set figure(gap: 0.7em)
  set figure.caption(separator: [. ])
  show figure.caption: it => block(width: 100%, align(left, text(size: small-size, it)))
  show figure.where(kind: table): set figure.caption(position: top)
  set list(indent: 0.4em, spacing: 0.62em, marker: text(fill: soft, [•]))
  show link: it => it
  set bibliography(style: "short.csl", title: "References")
  show bibliography: set text(size: 8pt)
  show bibliography: set par(leading: 0.46em, spacing: 0.5em, justify: false)
  show bibliography: it => {
    // The words of a link without what every link begins with. arXiv numbers stay on one line. The
    // rule that is written last works first.
    show "https://": none
    show regex("https://arxiv\\.org/abs/[0-9.]+"): found => box(found.text.slice(8))
    it
  }

  align(center, {
    block(below: 0.9em, text(size: 17pt, weight: "bold", title))
    block(below: 1.1em, text(size: 12pt, subtitle))
    block(below: 0.45em, author)
    block(below: 0.8em, text(fill: soft, place))
    block(below: 1.5em, text(size: small-size, fill: soft, notice))
  })
  pad(x: 0.45in, {
    align(center, block(below: 0.6em, strong[Abstract]))
    set text(size: 9.4pt)
    abstract
  })
  v(0.4em)
  body
}
