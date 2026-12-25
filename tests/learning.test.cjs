const { test } = require("node:test");
const assert = require("node:assert/strict");
const { koreaDate, reviewStatus, render } = require("../assets/js/learning.js");

test("Korean date changes at 15:00 UTC", () => {
  assert.equal(koreaDate(new Date("2026-12-25T14:59:59Z")), "2026-12-25");
  assert.equal(koreaDate(new Date("2026-12-25T15:00:00Z")), "2026-12-26");
});
test("due, overdue, and future review status", () => {
  assert.equal(reviewStatus("2026-12-25","2026-12-26"),"복습 지연");
  assert.equal(reviewStatus("2026-12-26","2026-12-26"),"오늘 복습");
  assert.equal(reviewStatus("2026-12-27","2026-12-26"),"복습 예정");
});
test("render sorts by date and counts only due rows", () => {
  const rows = ["2026-12-27","2026-12-26","2026-12-25"].map(date => {
    const status = { textContent: "", classList:{ toggle: (_,due) => { status.due = due; } } };
    return {dataset:{reviewDate:date}, status, querySelector:()=>status};
  });
  const order = [];
  const count = {};
  const list = {querySelectorAll:()=>rows, appendChild:row=>order.push(row.dataset.reviewDate)};
  const root = {getElementById:id=>id==="learning-review-list"?list:count};
  render(root,"2026-12-26");
  assert.deepEqual(order,["2026-12-25","2026-12-26","2026-12-27"]);
  assert.equal(count.textContent,"2");
  assert.equal(rows[0].status.due,false);
  assert.equal(rows[1].status.textContent,"오늘 복습");
});
test("no scheduled reviews renders zero", () => {
  const count = {};
  render({getElementById:id=>id==="learning-due-count"?count:null},"2026-12-26");
  assert.equal(count.textContent,"0");
});
