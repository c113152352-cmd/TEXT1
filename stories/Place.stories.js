import template from '../text1/place.html?raw';

function render(args) {
  const link = new URL('https://www.google.com/maps/search/');
  link.searchParams.set('api', '1');
  link.searchParams.set('query', '高雄市' + args.area + args.address + ' ' + args.name);
  const values = {...args, url: link.href};
  return template.replace(/\{(\w+)\}/g, (_, key) => {
    const node = document.createElement('span');
    node.textContent = values[key];
    return node.innerHTML;
  });
}

export default {
  title: 'TEXT1/地點卡片', render,
  args: {area: '岡山區', name: '岡山國中', address: '岡燕路238號', spots: 84},
};
export const School = {};
export const Community = {args: {area: '大社區', name: '老人文康活動中心', address: '金龍路65號', spots: 10}};
export const LongLabel = {args: {name: '測試用超長處所名稱'.repeat(6)}};
