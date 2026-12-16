import { describe, it, expect } from 'vitest'
import { parseTitlesFile } from '../utils/parseTitlesFile'

describe('parseTitlesFile', () => {
  it('reads one title per line from text files, trimming and dropping blanks and duplicates', () => {
    expect(parseTitlesFile('mal.txt', 'Brøk\r\n  Likninger \n\nBrøk\nGeometri')).toEqual([
      'Brøk',
      'Likninger',
      'Geometri',
    ])
  })

  it('does not split plain text lines on commas', () => {
    expect(parseTitlesFile('mal.txt', 'Brøk, desimal og prosent')).toEqual([
      'Brøk, desimal og prosent',
    ])
  })

  it('reads JSON lists of strings', () => {
    expect(parseTitlesFile('mal.json', '["A","B","A"]')).toEqual(['A', 'B'])
  })

  it('reads JSON objects with a titles key and lists of objects with a title key', () => {
    expect(parseTitlesFile('x.json', '{"titles":["A","B"]}')).toEqual(['A', 'B'])
    expect(parseTitlesFile('x.json', '[{"title":"A"},{"tittel":"B"}]')).toEqual(['A', 'B'])
  })

  it('throws a readable error for invalid JSON', () => {
    expect(() => parseTitlesFile('x.json', '[oops')).toThrow('Filen er ikke gyldig JSON')
  })

  it('takes the first CSV column, skips a header and handles semicolons and quotes', () => {
    expect(parseTitlesFile('x.csv', 'Tittel;Fag\nBrøk;Matte\n"Brøk; og prosent";Matte')).toEqual([
      'Brøk',
      'Brøk; og prosent',
    ])
    expect(parseTitlesFile('x.csv', '"Brøk, desimal","Matte"\nLikninger,Matte')).toEqual([
      'Brøk, desimal',
      'Likninger',
    ])
  })

  it('ignores a byte order mark', () => {
    expect(parseTitlesFile('x.txt', '﻿A\nB')).toEqual(['A', 'B'])
  })
})
