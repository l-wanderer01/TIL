/* Compare ISO calendar dates in KST, not the server build time. */
(function () {
  "use strict";
  function koreaDate(now = new Date()) {
    const parts = new Intl.DateTimeFormat("en", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(now);
    const values = Object.fromEntries(parts.map(({type,value}) => [type,value]));
    return [values.year, values.month, values.day].join("-");
  }
  function reviewStatus(date, today) {
    return date < today ? "복습 지연" : date === today ? "오늘 복습" : "복습 예정";
  }
  function render(root, today = koreaDate()) {
    const list = root.getElementById("learning-review-list");
    const count = root.getElementById("learning-due-count");
    if (!count) return;
    const rows = list ? [...list.querySelectorAll("[data-review-date]")] : [];
    rows.sort((a,b) => a.dataset.reviewDate.localeCompare(b.dataset.reviewDate));
    let due = 0;
    rows.forEach(row => {
      const date = row.dataset.reviewDate;
      const status = row.querySelector(".learning-review-status");
      const isDue = date <= today;
      if (isDue) due++;
      if (status) {
        status.textContent = reviewStatus(date,today);
        status.classList.toggle("is-due",isDue);
      }
      list.appendChild(row);
    });
    count.textContent = String(due);
  }
  if (typeof module !== "undefined" && module.exports) module.exports = {koreaDate,reviewStatus,render};
  if (typeof document !== "undefined") render(document);
})();
