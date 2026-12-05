-- Pandoc filter za Word verziju izveštaja. Markdown ostaje isti i na GitHub-u se prikazuje kao i ranije.
-- Stilovi koje filter dodeljuje definisani su u reference.docx.
--
-- Slike: pasus koji sadrži samo sliku dobija stil „Slika“, a pasus „*Slika N. …*“ stil
-- „Naslov slike“. Oba su centrirana, a slika ostaje na istoj strani sa svojim naslovom.
--
-- Tabele: svaka tabela zauzima celu širinu strane. Svaka kolona prvo dobija širinu svoje najduže
-- reči, da se reči ne lome, a ostatak širine deli se srazmerno dužini teksta u koloni.
-- Rečenica ispred naslova tabele („Uvod tabele“), naslov „*Tabela N. …*“ („Naslov tabele“) i
-- tabela do MAX_KEEP_ROWS redova („Ćelija tabele“) ostaju na istoj strani. Pasus odmah ispod
-- tabele („Posle tabele“) ima razmak od tabele.
--
-- Ostalo: blok sa podacima ispod naslova izveštaja („Podaci o radu“) ima razmak do Uvoda,
-- a poglavlje „Izvori“ počinje na novoj strani.

local TEXT_WIDTH_CM = 16.5   -- A4 bez margina iz reference.docx (3 cm levo, 1,5 cm desno)
local CHAR_CM = 0.21         -- prosečna širina znaka u Calibri 11
local PADDING_CM = 0.45      -- unutrašnja margina ćelije, levo i desno zajedno
local MAX_CHARS = 60         -- duži tekst se ionako prelama u više redova
local MAX_KEEP_ROWS = 10     -- veća tabela sme da se podeli na dve strane

-- Naslov drugog nivoa koji počinje na novoj strani. Prelom je deo samog naslova (pageBreakBefore),
-- a ne poseban prazan pasus, koji bi ostao sam na praznoj strani kad je prethodna strana tačno puna.
local function header_on_new_page(header)
  local text = pandoc.utils.stringify(header):gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
  return pandoc.RawBlock("openxml",
    '<w:p><w:pPr><w:pStyle w:val="Heading' .. header.level .. '"/><w:pageBreakBefore/></w:pPr>'
    .. '<w:r><w:t xml:space="preserve">' .. text .. '</w:t></w:r></w:p>')
end

local function styled(block, style)
  return pandoc.Div({ block }, { ["custom-style"] = style })
end

local function only_image(para)
  local images = 0
  for _, el in ipairs(para.content) do
    if el.t == "Image" then
      images = images + 1
    elseif el.t ~= "Space" and el.t ~= "SoftBreak" then
      return false
    end
  end
  return images == 1
end

-- Pasus „*Slika N. …*“ ili „*Tabela N. …*“
local function is_caption(para, word)
  local first = para.content[1]
  return #para.content == 1 and first.t == "Emph"
    and pandoc.utils.stringify(first):match("^" .. word .. " %d+%.") ~= nil
end

-- Za svaku kolonu: najduži tekst ćelije i najduža reč, u znakovima.
local function measure(rows, text, word)
  for _, row in ipairs(rows) do
    for i, cell in ipairs(row.cells) do
      local s = pandoc.utils.stringify(cell.contents)
      text[i] = math.max(text[i] or 0, utf8.len(s) or 0)
      for w in s:gmatch("%S+") do
        word[i] = math.max(word[i] or 0, utf8.len(w) or 0)
      end
    end
  end
end

local function cm(chars)
  return chars * CHAR_CM + PADDING_CM
end

local function set_widths(tbl)
  local text, word = {}, {}
  measure(tbl.head.rows, text, word)
  for _, body in ipairs(tbl.bodies) do
    measure(body.body, text, word)
  end
  local n = #tbl.colspecs
  local min, want, sum_min, sum_want = {}, {}, 0, 0
  for i = 1, n do
    min[i] = cm(word[i] or 0)
    want[i] = math.max(min[i], cm(math.min(MAX_CHARS, text[i] or 0)))
    sum_min = sum_min + min[i]
    sum_want = sum_want + want[i]
  end
  for i, spec in ipairs(tbl.colspecs) do
    local width
    if sum_want <= TEXT_WIDTH_CM then
      width = want[i] * TEXT_WIDTH_CM / sum_want          -- sve staje: raširi srazmerno
    elseif sum_min >= TEXT_WIDTH_CM then
      width = min[i] * TEXT_WIDTH_CM / sum_min            -- ni reči ne staju: smanji srazmerno
    else                                                  -- reči staju, ostatak po dužini teksta
      width = min[i] + (TEXT_WIDTH_CM - sum_min) * (want[i] - min[i]) / (sum_want - sum_min)
    end
    tbl.colspecs[i] = { spec[1], width / TEXT_WIDTH_CM }
  end
end

-- Manja tabela ostaje cela na jednoj strani: svaki pasus u ćelijama „drži se“ sledećeg.
local function keep_together(tbl)
  local rows = 0
  for _, body in ipairs(tbl.bodies) do
    rows = rows + #body.body
  end
  if rows > MAX_KEEP_ROWS then
    return
  end
  local function mark(row_list)
    for _, row in ipairs(row_list) do
      for _, cell in ipairs(row.cells) do
        cell.contents = { pandoc.Div(cell.contents, { ["custom-style"] = "Ćelija tabele" }) }
      end
    end
  end
  mark(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do
    mark(body.body)
  end
end

function Table(tbl)
  set_widths(tbl)
  keep_together(tbl)
  return tbl
end

function Blocks(blocks)
  local out = {}
  for _, block in ipairs(blocks) do
    local prev = out[#out]
    if block.t == "Para" then
      if only_image(block) then
        block = styled(block, "Slika")
      elseif is_caption(block, "Slika") then
        block = styled(block, "Naslov slike")
      elseif is_caption(block, "Tabela") then
        if prev and prev.t == "Para" then
          out[#out] = styled(prev, "Uvod tabele")
        end
        block = styled(block, "Naslov tabele")
      elseif prev and prev.t == "Table" then
        block = styled(block, "Posle tabele")
      elseif prev and prev.t == "Header" and prev.level == 1 then
        block = styled(block, "Podaci o radu")
      end
    elseif block.t == "Header" and pandoc.utils.stringify(block):match("Izvori$") then
      block = header_on_new_page(block)
    end
    table.insert(out, block)
  end
  return out
end
