-- Keep citation text and links in standard Markdown paragraphs.
function Div(block)
  if block.classes:includes("csl-bib-body") or block.classes:includes("csl-entry") then
    return block.content
  end
end

function Span(inline)
  if inline.classes:includes("csl-left-margin") or inline.classes:includes("csl-right-inline") then
    return inline.content
  end
end
