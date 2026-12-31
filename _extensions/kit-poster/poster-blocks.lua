-- poster-blocks.lua — Minimal 3-div bridge: `.box`, `.colbreak`, `.references`

local function esc_str(s) return (s or ""):gsub("\\", "\\\\"):gsub('"', '\\"') end
local function opt_arg(k, v) return (v and v ~= "") and (k .. ": [" .. v:gsub("%*", "\\*") .. "]") or nil end

-- Keep file paths / URLs / email / logo keywords unescaped in Typst
function Meta(m)
  if FORMAT ~= "typst" then return nil end
  for _, k in ipairs({ "left-logo", "right-logo", "foot-logo", "author-qr-url", "qr-url", "email" }) do
    if m[k] then
      local s = pandoc.utils.stringify(m[k])
      if s ~= "" then m[k] = pandoc.MetaInlines({ pandoc.RawInline("typst", s) }) end
    end
  end
  if m["author-qrs"] and m["author-qrs"].t == "MetaList" then
    for _, item in ipairs(m["author-qrs"]) do
      if item.t == "MetaMap" and item["url"] then
        local u = pandoc.utils.stringify(item["url"])
        item["url"] = pandoc.MetaInlines({ pandoc.RawInline("typst", u) })
      end
    end
  end
  return m
end

local function as_steps(content)
  if #content ~= 1 or content[1].t ~= "BulletList" then return nil end
  local out = {}
  for _, item in ipairs(content[1].content) do
    local n, h, d = pandoc.utils.stringify(item):match("^%s*(.-)%s*|%s*(.-)%s*|%s*(.-)%s*$")
    if not (n and h and d) then return nil end
    local d_typ = d:gsub("%*", "\\*"):gsub("(%s)z(%s)", "%1_z_%2"):gsub("(%s)z%-", "%1_z_-")
    table.insert(out, string.format('("%s", [%s], [%s])', esc_str(n), h, d_typ))
  end
  return #out > 0 and out or nil
end

local function as_single_image(content)
  if #content ~= 1 then return nil end
  local src, cnt = nil, 0
  pandoc.walk_block(content[1], { Image = function(img) cnt = cnt + 1; src = img.src end })
  return (cnt == 1) and src or nil
end

function Div(el)
  if FORMAT ~= "typst" then return nil end

  if el.classes:includes("colbreak") then
    return pandoc.RawBlock("typst", "#colbreak()")
  end

  if el.classes:includes("box") then
    local args = {}
    local t, n = opt_arg("title", el.attributes["title"]), opt_arg("note", el.attributes["note"])
    if t then table.insert(args, t) end
    if n then table.insert(args, n) end
    if el.attributes["size"] and el.attributes["size"] ~= "" then
      table.insert(args, "size: " .. el.attributes["size"])
    end
    if el.attributes["shadow"] == "false" then table.insert(args, "shadow: false") end

    local steps = as_steps(el.content)
    if steps then
      return pandoc.RawBlock("typst", "#poster-box(" .. table.concat(args, ", ") .. ")[#step-row(" .. table.concat(steps, ", ") .. ")]")
    end
    local img = as_single_image(el.content)
    if img then
      local w = el.attributes["width"] or "96%"
      return pandoc.RawBlock("typst", '#poster-box(' .. table.concat(args, ", ") .. ')[#image("' .. esc_str(img) .. '", width: ' .. w .. ')]')
    end
    local blocks = pandoc.List({ pandoc.RawBlock("typst", "#poster-box(" .. table.concat(args, ", ") .. ")[") })
    blocks:extend(el.content)
    blocks:insert(pandoc.RawBlock("typst", "]"))
    return blocks
  end

  if el.classes:includes("references") then
    local t = opt_arg("title", el.attributes["title"])
    local open = t and ("#references(" .. t .. ")[") or "#references["
    local blocks = pandoc.List({ pandoc.RawBlock("typst", open) })
    blocks:extend(el.content)
    blocks:insert(pandoc.RawBlock("typst", "]"))
    return blocks
  end

  return nil
end
