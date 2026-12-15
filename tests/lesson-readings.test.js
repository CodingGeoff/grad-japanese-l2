// Regression checks for contextual readings; run with node tests/lesson-readings.test.js.
const assert = require('node:assert/strict');
global.window = {};
require('../docs/data.js');
require('../docs/lessons.js');
const plan = window.PLAN;
const lesson = id => plan.lessons.find(item => item.id === id);
const r1 = lesson('L01-R1').sents[3];
assert.match(r1, /卒業<rt>そつぎょう<\/rt><\/ruby>した<ruby>後<rt>あと<\/rt><\/ruby>は/);
const room = lesson('L02-R2').sents;
for (const index of [0, 5]) {
  assert.match(room[index], /勉強<rt>べんきょう<\/rt><\/ruby><ruby>部屋<rt>べや<\/rt><\/ruby>/);
}
const exam = word => plan.examHanzi.find(item => item.kanji === word);
assert.equal(exam('錯覚').reading, 'さっかく');
assert.match(exam('錯覚').ruby, /<rt>さっかく<\/rt>/);
assert.equal(exam('念願の').reading, 'ねんがんの');
assert.equal(exam('念願の').ruby, '<ruby>念願<rt>ねんがん<\/rt><\/ruby>の');
const daily = plan.days.map(day => day.html).join('\n');
assert.ok(daily.includes('した<ruby>後<rt>あと</rt></ruby>は'));
assert.ok(!daily.includes('した<ruby>後<rt>のち</rt></ruby>は'));
assert.ok(!daily.includes('かっかく'));
assert.ok(!daily.includes('<ruby>勉強<rt>べんきょう</rt></ruby><ruby>部屋<rt>へや</rt></ruby>'));
assert.match(lesson('L01-R2').sents.find(s => s.includes('故郷')), /故郷<rt>ふるさと<\/rt>/);
assert.match(lesson('L03-R2').sents.find(s => s.includes('風<rt>')), /風<rt>ふう<\/rt>/);
for (const wrong of [
  '<ruby>時<rt>ときどき</rt></ruby>々', '<ruby>少<rt>しょうしょう</rt></ruby>々',
  '<ruby>様<rt>さまざまな</rt></ruby>々な', '<ruby>国<rt>くにぐに</rt></ruby>々',
  '<ruby>人<rt>ひとびと</rt></ruby>々', '<ruby>悠<rt>ゆうゆう</rt></ruby>々',
  '<ruby>片<rt>へん</rt></ruby>ひざ', '<ruby>絶<rt>ぜ</rt></ruby>って',
  '<ruby>遮<rt>しゃ</rt></ruby>って', '<ruby>鮮<rt>せん</rt></ruby>やか',
  '<ruby>二年<rt>にねん</rt></ruby><ruby>生<rt>なま</rt></ruby>',
  '<ruby>着<rt>ちゃく</rt></ruby>ます', '<ruby>風<rt>かぜ</rt></ruby>があった'
]) assert.ok(!daily.includes(wrong), `Incorrect daily ruby: ${wrong}`);

console.log('Reading regression checks passed.');
