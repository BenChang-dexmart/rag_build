  // The hand-off by mail (DEXRAG_HUMAN_MAIL=1). deploy/tickets.mail_page puts the texts in place of those of the ticket form in
  // index.html, and what stands below the empty line in place of ticketBox.
  TEXT.hand = { zh: "寄給真人處理", en: "Send to a person" };
  const MAIL = {
    now: { zh: "案件 {ticket}：{state}", en: "Case {ticket}: {state}" }, exists: { zh: "已有案件 {ticket}。", en: "There is already a case {ticket}." },
    state: { pending: { zh: "待寄出", en: "waiting to be sent" }, sent: { zh: "已寄出", en: "sent" }, failed: { zh: "寄送失敗，請稍後再試", en: "could not be sent; please try again later" } },
    model: { zh: "型號（可略過）", en: "Model (optional)" }, alarm: { zh: "警報碼或燈號（可略過）", en: "Alarm code or LED pattern (optional)" },
    symptom: { zh: "現象（可略過）", en: "What happens (optional)" }, wiring: { zh: "接線或供電（可略過）", en: "Wiring or power supply (optional)" },
    name: { zh: "姓名", en: "Name" }, email: { zh: "Email（必填）", en: "Email (required)" },
    badEmail: { zh: "請填寫正確的 Email，公司人員才能回信給您。", en: "Please enter a valid email address so that our staff can reply to you." },
    failed: { zh: "目前無法處理，請稍後再試。", en: "This cannot be done right now; please try again later." },
    preview: { zh: "預覽", en: "Preview" }, send: { zh: "確認寄出", en: "Confirm and send" }, edit: { zh: "返回修改", en: "Back to edit" },
    sheet: { zh: "以下內容會寄給公司人員", en: "This will be sent to our staff. It is laid out in Chinese for them; your own words are unchanged." },
    replyTo: { zh: "回信會寄到 {to}", en: "The reply will go to {to}" }
  };

    function mailState(state, ticket) {
      msg.textContent = tr(MAIL.state[state] ? MAIL.now : MAIL.exists, { ticket: ticket, state: MAIL.state[state] && tr(MAIL.state[state]) });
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
      field(form, tr(TEXT.category), cat);
      const known = { model: line(tr(MAIL.model)), alarm: line(tr(MAIL.alarm)), symptom: document.createElement("textarea") };
      known.symptom.maxLength = 1000; known.symptom.rows = 2;
      field(form, tr(MAIL.symptom), known.symptom);
      known.wiring = line(tr(MAIL.wiring));
      const name = line(tr(MAIL.name)), mail = line(tr(MAIL.email), "email");
      name.maxLength = 80; name.autocomplete = "name"; mail.autocomplete = "email"; mail.required = true;
      const button = function (parent, cls, text) { const b = parent.appendChild(node("button", cls, text)); b.type = "button"; return b; };
      const toSheet = button(form.appendChild(node("div", "buttons")), "primary", tr(MAIL.preview));
      const body = function () {
        const details = {};
        Object.keys(known).forEach(function (k) { details[k] = known[k].value; });
        return { request_id: rid, category: cat.value, source: source, contact_name: name.value, contact_email: mail.value, case_details: details, lang: lang };
      };
      const tell = function (text) { say.textContent = text; say.scrollIntoView({ block: "nearest" }); };
      const refused = function (r) {
        if (r.status === 401) { goToLogin(); return; }
        tell(typeof r.data.message === "string" ? r.data.message : tr(MAIL.failed));
      };
      const back = function () { sheet.classList.add("hidden"); form.classList.remove("hidden"); focusOn(form); };
      toSheet.addEventListener("click", async function () {
        say.textContent = "";
        if (!mail.value.trim() || !mail.checkValidity()) { mail.focus(); tell(tr(MAIL.badEmail)); return; }
        toSheet.disabled = true;
        const wanted = body(), r = await postJSON("/api/tickets/preview", wanted);
        toSheet.disabled = false;
        if (r.status !== 200) { refused(r); return; }
        sheet.replaceChildren(node("div", "mail-note", tr(MAIL.sheet)), node("div", "mail-subject", r.data.subject),
                              node("div", "trial-note", tr(MAIL.replyTo, { to: r.data.reply_to })), node("div", "mail-text", r.data.text));
        const row = sheet.appendChild(node("div", "buttons"));
        const send = button(row, "primary", tr(MAIL.send)), edit = button(row, "act", tr(MAIL.edit));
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
      ["model", "alarm"].forEach(function (k) { if (!known[k].value) known[k].value = draft.case_details[k].split("、").join(tr(TEXT.comma)); });
    }
