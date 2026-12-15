// Turns an uploaded file into a list of titles for a TitleCollection (a JSON list of strings).
// Supported: .json (list of strings, list of {title}, or {titles: [...]}), .csv (first column),
// and plain text with one title per line.

const TITLE_KEYS = ['titles', 'titler', 'title', 'tittel']
const HEADER_NAMES = ['title', 'titles', 'tittel', 'titler', 'mål', 'maal']

const fromJson = (value: unknown): string[] => {
  if (typeof value === 'string') return [value]
  if (Array.isArray(value)) return value.flatMap(fromJson)
  if (value && typeof value === 'object') {
    const record = value as Record<string, unknown>
    const key = TITLE_KEYS.find(k => k in record)
    if (key) return fromJson(record[key])
  }
  return []
}

// First cell of a CSV line, respects "quoted, values" and "" escapes
const firstCsvCell = (line: string, delimiter: string): string => {
  if (line.startsWith('"')) {
    let cell = ''
    for (let i = 1; i < line.length; i++) {
      if (line[i] === '"') {
        if (line[i + 1] === '"') {
          cell += '"'
          i++
        } else break
      } else cell += line[i]
    }
    return cell
  }
  const end = line.indexOf(delimiter)
  return end === -1 ? line : line.slice(0, end)
}

const fromCsv = (text: string): string[] => {
  const lines = text.split(/\r?\n/).filter(line => line.trim() !== '')
  // Excel in Norwegian locales exports with semicolon
  const delimiter = lines.some(l => l.includes(';'))
    ? ';'
    : lines.some(l => l.includes('\t'))
      ? '\t'
      : ','
  const cells = lines.map(line => firstCsvCell(line, delimiter))
  if (cells.length && HEADER_NAMES.includes(cells[0].trim().toLowerCase())) cells.shift()
  return cells
}

export const parseTitlesFile = (fileName: string, rawText: string): string[] => {
  const text = rawText.replace(/^﻿/, '')
  const extension = fileName.toLowerCase().split('.').pop()
  let titles: string[]
  if (extension === 'json') {
    let parsed: unknown
    try {
      parsed = JSON.parse(text)
    } catch {
      throw new Error('Filen er ikke gyldig JSON')
    }
    titles = fromJson(parsed)
  } else if (extension === 'csv') {
    titles = fromCsv(text)
  } else {
    titles = text.split(/\r?\n/)
  }
  const seen = new Set<string>()
  return titles
    .map(title => title.trim())
    .filter(title => {
      if (title === '' || seen.has(title)) return false
      seen.add(title)
      return true
    })
}
