    // The hand-off by mail (DEXRAG_HUMAN_MAIL=1): deploy/tickets.mail_page puts this in place of ticketBox in index.html.
    const MAIL_STATE = { pending: "待寄出", sent: "已寄出", failed: "寄送失敗，請稍後再試" };
    function mailState(state, ticket) {
      msg.textContent = MAIL_STATE[state] ? "案件 " + ticket + "：" + MAIL_STATE[state] : "已有案件 " + ticket + "。";
      hand.disabled = state !== "failed";
      if (state === "pending") watchMail(ticket, 0);
    }
    function watchMail(ticket, asked) {  // until the mail server has taken it or refused it
      window.setTimeout(async function () {
        if (!msg.isConnected) return;
        const got = await fetch("/api/tickets").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
        const mine = got && got.items.find(function (x) { return x.request_id === rid; });
        if (mine && mine.mail !== "pending") mailState(mine.mail, ticket);
        else watchMail(ticket, asked + 1);
      }, asked < 10 ? 2000 : 30000);
    }
    async function ticketBox(source) {
      if (!open("ticket")) return;
      const mine = box;
      const line = function (label, type) {
        const el = document.createElement("input");
        el.type = type || "text";
        el.maxLength = type ? 254 : 1000;
        field(form, label, el);
        return el;
      };
      const form = box.appendChild(node("div", "mail-form")), sheet = box.appendChild(node("div", "mail-sheet hidden"));
      const say = box.appendChild(node("div", "mail-say"));
      say.setAttribute("role", "status");
      form.tabIndex = sheet.tabIndex = msg.tabIndex = -1;  // what replaces the pressed button takes the focus, never a button that sends
      const focusOn = function (el) { el.focus({ preventScroll: true }); };
      const cat = selectOf(TICKET_CATEGORIES, data.ticket_offer || "engineering");
      field(form, "類別", cat);
      const known = { model: line("型號（可略過）"), alarm: line("警報碼或燈號（可略過）"), symptom: document.createElement("textarea") };
      known.symptom.maxLength = 1000; known.symptom.rows = 2;
      field(form, "現象（可略過）", known.symptom);
      known.wiring = line("接線或供電（可略過）");
      const name = line("姓名"), mail = line("Email（必填）", "email");
      name.maxLength = 80; name.autocomplete = "name"; mail.autocomplete = "email"; mail.required = true;
      const button = function (parent, cls, text) { const b = parent.appendChild(node("button", cls, text)); b.type = "button"; return b; };
      const toSheet = button(form.appendChild(node("div", "buttons")), "primary", "預覽");
      const body = function () {
        const details = {};
        Object.keys(known).forEach(function (k) { details[k] = known[k].value; });
        return { request_id: rid, category: cat.value, source: source, contact_name: name.value, contact_email: mail.value, case_details: details };
      };
      const tell = function (text) { say.textContent = text; say.scrollIntoView({ block: "nearest" }); };
      const refused = function (r) {
        if (r.status === 401) { goToLogin(); return; }
        tell(typeof r.data.message === "string" ? r.data.message : "目前無法處理，請稍後再試。");
      };
      const back = function () { sheet.classList.add("hidden"); form.classList.remove("hidden"); focusOn(form); };
      toSheet.addEventListener("click", async function () {
        say.textContent = "";
        if (!mail.value.trim() || !mail.checkValidity()) { mail.focus(); tell("請填寫正確的 Email，公司人員才能回信給您。"); return; }
        toSheet.disabled = true;
        const wanted = body(), r = await postJSON("/api/tickets/preview", wanted);
        toSheet.disabled = false;
        if (r.status !== 200) { refused(r); return; }
        sheet.replaceChildren(node("div", "mail-note", "以下內容會寄給公司人員"), node("div", "mail-subject", r.data.subject),
                              node("div", "trial-note", "回信會寄到 " + r.data.reply_to), node("div", "mail-text", r.data.text));
        const row = sheet.appendChild(node("div", "buttons"));
        const send = button(row, "primary", "確認寄出"), edit = button(row, "act", "返回修改");
        edit.addEventListener("click", function () { say.textContent = ""; back(); });
        send.addEventListener("click", async function () {
          send.disabled = edit.disabled = true;
          const s = await postJSON("/api/tickets", Object.assign(wanted, { preview: r.data.preview }));
          send.disabled = edit.disabled = false;
          if (s.status === 200 || s.status === 409 && s.data.error === "exists") { mailState(s.data.mail, s.data.ticket); close(); focusOn(msg); return; }
          if (s.data.error === "changed") back();
          refused(s);
        });
        form.classList.add("hidden");
        sheet.classList.remove("hidden");
        focusOn(sheet);
        sheet.scrollIntoView({ behavior: "smooth", block: "start" });  // read from its first line
      });
      show();
      const draft = await fetch("/api/tickets/draft?request_id=" + encodeURIComponent(rid)).then(function (r) { return r.ok ? r.json() : null; })
        .catch(function () { return null; });
      if (!draft || box !== mine) return;
      if (!name.value) name.value = draft.contact_name;
      ["model", "alarm"].forEach(function (k) { if (!known[k].value) known[k].value = draft.case_details[k]; });
    }
