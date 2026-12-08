// Attribution shared by the RFCXML, web and whitepaper renderers.
// The licences the wording names, by their SPDX id.
export const LICENCES = Object.freeze({
  'CC-BY-4.0': { name: 'CC BY 4.0', title: 'Creative Commons Attribution 4.0 International', url: 'https://creativecommons.org/licenses/by/4.0/' },
  'Apache-2.0': { name: 'Apache-2.0', title: 'Apache License, Version 2.0', url: 'https://www.apache.org/licenses/LICENSE-2.0' },
})

const field = (cff, key) => {
  const m = new RegExp(`^[\\s-]*${key}:\\s*"?([^"\\n]*?)"?\\s*$`, 'm').exec(cff)
  if (!m) throw new Error(`CITATION.cff: no ${key}:`)
  return m[1]
}

export function sourceAttribution(read, { version, date }) {
  if (read('LICENSE-docs') === null) return null
  const notice = read('NOTICE'), cff = read('CITATION.cff')
  if (notice === null || cff === null) throw new Error('LICENSE-docs without NOTICE or CITATION.cff: the licence wording has nothing to read')
  const c = /^Copyright (\d{4}) (.+)$/m.exec(notice)
  if (!c) throw new Error('NOTICE: no "Copyright <year> <holder>" line')
  const [, year, holder] = c
  const title = field(cff, 'title')
  const author = `${field(cff, 'given-names')} ${field(cff, 'family-names')}`
  const url = field(cff, 'url')
  const text = LICENCES[field(cff, 'license')]
  if (!text) throw new Error(`CITATION.cff: license ${field(cff, 'license')} is not one this wording names`)
  if (author !== holder) throw new Error(`NOTICE names ${holder} as the copyright holder, CITATION.cff ${author} as the author`)

  const tail = `, by ${author}, version ${version} (${date}), ${url}, licensed under ${text.name} (${text.url}).`
  return { title, author, holder, licence: text, copyright: `© ${year} ${holder}`, tail, line: title + tail }
}
