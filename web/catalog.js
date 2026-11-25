export const kinds = [['all', '全部'], ['dou', '枓类'], ['gong', '栱类'], ['ang', '昂类'], ['accessory', '附属构件'], ['special', '专用件'], ['reference', '比例样块']];
export const kindNames = Object.fromEntries(kinds);
export const normalize = value => String(value).toLowerCase().replaceAll('斗', '枓').replaceAll('拱', '栱').trim();
export function filterParts(parts, { kind = 'all', asset = 'all', tradition = 'all', role = 'all', query = '' } = {}) {
  const terms = normalize(query).split(/\s+/).filter(Boolean);
  return parts.filter(part => (role === 'all' || part.objectRole === role) && (kind === 'all' || part.kind === kind) && (asset === 'all' || part.assetClass === asset) && (tradition === 'all' || part.tradition === tradition) && terms.every(term => normalize(`${part.id} ${part.name} ${part.assetClass} ${kindNames[part.kind]} ${part.tradition || ''} ${part.geometryScope || ''}`).includes(term)));
}
export const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
export const formatNumber = value => Number(value.toFixed(2)).toLocaleString('zh-CN');
export function parseRoute(hash) {
  const [section, id] = hash.replace(/^#\/?/, '').split('/');
  return { section: ['parts', 'assemblies', 'about'].includes(section) ? section : 'parts', id: id ? decodeURIComponent(id) : null };
}
