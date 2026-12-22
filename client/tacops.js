(() => {
  "use strict";

  const $ = (s) => document.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const LS = {
    get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
  };
  const PLATFORM_COLOR = { facebook: "#1877F2", x: "#F4F3EF", google: "#EA4335", reddit: "#FF4500", youtube: "#FF0000", instagram: "#E1306C", linkedin: "#0A66C2", tiktok: "#25F4EE" };
  const PLATFORM_MARK = { facebook: "f", x: "X", google: "G", reddit: "r", youtube: "▶", instagram: "ig", linkedin: "in", tiktok: "tt" };

  const state = {
    me: null, identity: null, identities: [], groups: [], gid: null, group: null,
    events: [], vault: null, platforms: [], relay: null, mode: "group", shortsOnly: false,
    selected: new Set(LS.get("tacops.platforms", [])), sort: "hot", q: "", votes: LS.get("tacops.votes", {}),
    cover: LS.get("tacops.cover", {}), skin: LS.get("tacops.skin", "reddit"), scene: (() => { const v = LS.get("tacops.scene", "tacops"); return v === "glasswing" ? "tacops" : v; })(),
  };

  function rgba(hex, a) { const h = String(hex || "#D3E2EE").replace("#", ""); const n = parseInt(h, 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`; }
  function setServiceTint(hex) {
    const root = document.documentElement;
    const c = hex || "#D3E2EE";
    root.style.setProperty("--service", c);
    root.style.setProperty("--service-soft", rgba(c, hex ? .12 : .09));
    root.style.setProperty("--service-glow", rgba(c, hex ? .22 : .16));
  }

  function applySkin(skin, save = true) {
    document.body.classList.toggle("reddit", skin === "reddit");
    state.skin = skin === "glass" ? "glass" : "reddit";
    const b = $("#skinBtn");
    if (b) b.textContent = state.skin === "reddit" ? "REDDIT" : "GLASS";
    if (save) LS.set("tacops.skin", state.skin);
  }

  function applyScene(id, save = true) {
    const p = state.platforms.find((x) => x.id === id);
    state.scene = p ? p.id : "tacops";
    setServiceTint(p ? PLATFORM_COLOR[p.id] : null);
    const pill = $("#scenePill");
    if (pill) {
      pill.textContent = p ? p.name.toUpperCase() : "TACOPS";
      pill.style.setProperty("--pc", p ? PLATFORM_COLOR[p.id] : "#D3E2EE");
    }
    if (save) LS.set("tacops.scene", state.scene);
  }

  async function api(path, opt = {}) {
    const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opt });
    let d;
    try { d = await r.json(); } catch { throw new Error("Bad response from local server"); }
    if (!r.ok || d.ok === false) throw new Error(d.error || `HTTP ${r.status}`);
    return d;
  }

  function toast(msg, bad = false) {
    const t = $("#toast");
    t.textContent = msg;
    t.style.borderColor = bad ? "rgba(239,138,112,.5)" : "rgba(244,239,230,.14)";
    t.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove("show"), 3200);
  }

  async function copy(text) {
    try { await navigator.clipboard.writeText(text); toast("Copied"); }
    catch { toast("Copy failed — select the text manually", true); }
  }

  function rel(ts) {
    const d = new Date(ts);
    if (Number.isNaN(+d)) return ts || "";
    const s = Math.max(1, Math.floor((Date.now() - +d) / 1000));
    if (s < 60) return `${s}s`;
    if (s < 3600) return `${Math.floor(s / 60)}m`;
    if (s < 86400) return `${Math.floor(s / 3600)}h`;
    if (s < 604800) return `${Math.floor(s / 86400)}d`;
    return d.toLocaleDateString();
  }

  function nameFor(pub) {
    const hit = state.identities.find((i) => i.public === pub);
    return hit ? hit.handle : (pub ? pub.slice(0, 8) : "unknown");
  }

  function initial(s) { return (s || "?").trim().slice(0, 1).toUpperCase(); }

  // ---- modal -------------------------------------------------------------
  function openModal(title, body, foot = "") {
    $("#modalTitle").textContent = title;
    $("#modalBody").innerHTML = body;
    $("#modalFoot").innerHTML = foot;
    $("#modal").classList.add("open");
    $("#modal").setAttribute("aria-hidden", "false");
  }
  function closeModal() {
    $("#modal").classList.remove("open");
    $("#modal").setAttribute("aria-hidden", "true");
  }

  // ---- identity ----------------------------------------------------------
  function setIdentity(handle) {
    const id = state.identities.find((i) => i.handle === handle);
    if (!id) return false;
    state.me = handle; state.identity = id;
    LS.set("tacops.handle", handle);
    $("#idName").textContent = handle;
    $("#avatar").textContent = initial(handle);
    $("#composerAvatar").textContent = initial(handle);
    $("#composerName").textContent = handle;
    $("#idMeta").textContent = `${id.public.slice(0, 12)}… · X25519 ready`;
    $("#idPill").textContent = `u/${handle}`;
    $("#idPill").className = "pill ok";
    $("#idPill").title = id.public;
    $("#newIdBtn").style.display = "none";
    return true;
  }

  function identityModal(mode = "create") {
    const list = state.identities.map((i) => `<button class="wide" data-pick="${esc(i.handle)}" style="text-align:left;margin-top:6px">${esc(i.handle)} <span class="mono">${esc(i.public.slice(0, 10))}…</span></button>`).join("");
    openModal(mode === "switch" ? "Switch identity" : "Create identity",
      `${mode === "switch" ? `<p>Local identities on this node:</p>${list || "<p>None yet.</p>"}` : ""}
       <div class="field"><label>Handle</label><input id="idHandle" placeholder="architect" autocomplete="off"></div>
       <p class="mono">The Ed25519 signing key and X25519 vault key are generated locally. The server never asks for a platform password.</p>`,
      `<button class="tiny" id="idCancel">Cancel</button><button class="primary" id="idCreate">Create</button>`);
    $("#idCancel").onclick = closeModal;
    $("#idCreate").onclick = async () => {
      const h = ($("#idHandle").value || "").trim().toLowerCase();
      if (!/^[a-z0-9_-]{2,32}$/.test(h)) return toast("Handle: 2–32 chars a-z 0-9 _ -", true);
      const exists = state.identities.some((i) => i.handle === h);
      if (exists) { closeModal(); if (setIdentity(h)) toast(`Using existing identity ${h}`); return; }
      try {
        await api("/api/identity", { method: "POST", body: JSON.stringify({ handle: h }) });
        await loadState();
        setIdentity(h);
        closeModal();
        toast(`Identity ${h} created`);
      } catch (e) { toast(e.message, true); }
    };
    $$("#modalBody [data-pick]").forEach((b) => b.onclick = () => {
      closeModal(); if (setIdentity(b.dataset.pick)) toast(`Using ${b.dataset.pick}`);
    });
  }

  // ---- groups ------------------------------------------------------------
  function renderGroups() {
    const el = $("#groupList");
    if (!state.groups.length) { el.innerHTML = `<div class="empty small">No groups yet. Create one.</div>`; return; }
    el.innerHTML = state.groups.map((g) => `
      <button class="group ${g.id === state.gid ? "active" : ""}" data-gid="${g.id}">
        <b>t/${esc(g.name)}</b><span>${g.events ?? 0} events · ${g.vault?.ready ? `${g.vault.members} key${g.vault.members === 1 ? "" : "s"}` : "no vault"}</span>
      </button>`).join("");
    $$("#groupList .group").forEach((b) => b.onclick = () => selectGroup(b.dataset.gid));
  }

  async function selectGroup(gid) {
    if (!gid) return;
    try {
      const d = await api(`/api/groups/${gid}`);
      state.gid = gid; state.group = d.group; state.events = d.events || [];
      state.vault = d.vault || null;
      LS.set("tacops.group", gid);
      const u = new URL(location.href); u.searchParams.set("g", gid); history.replaceState(null, "", u);
      $("#crumb").textContent = `t/${state.group.name}`;
      $("#composerGroup").textContent = `t/${state.group.name}`;
      $("#postBtn").disabled = false;
      renderGroups(); renderVault(); renderFeed();
      $("#postText").placeholder = `Post locally in t/${state.group.name} — same post look, encrypted inside the group.`;
    } catch (e) { toast(e.message, true); }
  }

  function groupModal() {
    const suggested = "New group";
    openModal("Create a group",
      `<div class="field"><label>Group name</label><input id="gName" value="${esc(suggested)}" placeholder="TacOps" autocomplete="off"></div>
       <p class="mono">Keys are generated and wrapped automatically. After creation you get a join link; no key entry is needed.</p>`,
      `<button class="tiny" id="gCancel">Cancel</button><button class="primary" id="gCreate">Create &amp; show key</button>`);
    $("#gCancel").onclick = closeModal;
    const create = async () => {
      if (!state.me) { closeModal(); identityModal(); return; }
      const name = ($("#gName").value || "").trim();
      if (!name) return toast("Name required", true);
      try {
        const d = await api("/api/groups", { method: "POST", body: JSON.stringify({ handle: state.me, name }) });
        await loadState(); closeModal(); await selectGroup(d.group.id);
        groupAccessModal();
        toast(`t/${name} created; keys handled`);
      } catch (e) { toast(e.message, true); }
    };
    $("#gCreate").onclick = create;
    $("#gName").addEventListener("keydown", (e) => { if (e.key === "Enter") create(); });
    $("#gName").focus(); $("#gName").select();
  }

  function groupAccessModal() {
    if (!state.gid || !state.group) return toast("Select a group first", true);
    const g = state.group;
    const link = `${location.origin}/tacops?g=${g.id}`;
    const policy = g.policy?.join === "invite" ? "invite only — creator controls admission" : "open — link is enough";
    openModal("Group access",
      `<p>Keys are generated and wrapped automatically. No key entry is needed; share the link or group ID only.</p>
       <div class="vaultbox">
         <div class="vaultrow"><span>Group</span><b>t/${esc(g.name || g.id)}</b></div>
         <div class="vaultrow"><span>Group ID</span><code>${g.id}</code></div>
         <div class="vaultrow"><span>Join link</span><code style="max-width:230px">${esc(link)}</code></div>
         <div class="vaultrow"><span>Vault key</span><code>${state.vault?.fingerprint || "not ready"}</code></div>
         <div class="vaultrow"><span>Join policy</span><b>${policy}</b></div>
       </div>
       <p class="mono">Keep this sheet for edge cases. Normal joins do not ask for a key.</p>`,
      `<button class="tiny" id="accLink">Copy link</button><button class="tiny" id="accId">Copy ID</button><button class="primary" id="accDone">Done</button>`);
    $("#accDone").onclick = closeModal;
    $("#accLink").onclick = () => copy(link);
    $("#accId").onclick = () => copy(g.id);
  }

  function removeGroupModal() {
    if (!state.gid || !state.group) return toast("Select a group first", true);
    const gid = state.gid, name = state.group.name || gid;
    openModal("Remove group",
      `<p>Remove <b>t/${esc(name)}</b> from this device?</p>
       <p class="mono">This deletes the local group folder and its vault. Copies on relays are not deleted.</p>`,
      `<button class="tiny" id="rmCancel">Cancel</button><button class="wide danger" id="rmGo" style="margin:0">Remove group</button>`);
    $("#rmCancel").onclick = closeModal;
    $("#rmGo").onclick = async () => {
      try {
        await api(`/api/groups/${gid}/remove`, { method: "POST", body: JSON.stringify({ handle: state.me }) });
        state.gid = null; state.group = null; state.events = []; state.vault = null;
        $("#crumb").textContent = "t/acops · select a group";
        $("#composerGroup").textContent = "no group";
        $("#postBtn").disabled = true;
        await loadState(); closeModal(); renderGroups(); renderVault(); renderFeed();
        if (state.groups[0]) await selectGroup(state.groups[0].id);
        toast(`t/${name} removed from this device`);
      } catch (e) { toast(e.message, true); }
    };
  }

  async function joinModal() {
    let groups = [];
    try { groups = (await api("/api/groups")).groups || []; }
    catch (e) { groups = state.groups; }
    groups = [...groups].sort((a, b) => String(a.name || "").localeCompare(String(b.name || "")));
    let selected = null;

    const renderList = (q = "") => {
      const term = q.trim().toLowerCase();
      const rows = groups.filter((g) => !term || String(g.name || "").toLowerCase().includes(term) || g.id.includes(term));
      const el = $("#joinList");
      if (!el) return;
      el.innerHTML = rows.length ? rows.map((g) => `
        <button class="join-item" data-jgid="${g.id}">
          <b>t/${esc(g.name || g.id)}</b>
          <span class="mono">${g.id}</span>
          <span class="jm">${g.policy?.join === "invite" ? "invite" : "open"} · ${g.events ?? 0} events</span>
        </button>`).join("") : `<div class="empty small">No groups match.</div>`;
      $$("#joinList [data-jgid]").forEach((b) => b.onclick = () => {
        selected = b.dataset.jgid;
        $$("#joinList [data-jgid]").forEach((x) => x.classList.toggle("on", x === b));
        const g = groups.find((x) => x.id === selected);
        $("#jHint").textContent = state.groups.some((x) => x.id === selected)
          ? `Open t/${g?.name || selected} — already on this node.`
          : `Join t/${g?.name || selected} with an invite if required.`;
        $("#jGo").disabled = false;
        $("#jGo").textContent = state.groups.some((x) => x.id === selected) ? "Open group" : "Join group";
      });
    };

    openModal("Join a group",
      `<div class="field"><label>Find a group</label><input id="joinSearch" placeholder="Search by name or group id" autocomplete="off"></div>
       <div class="join-list" id="joinList"></div>
       <p class="mono" id="jHint">Select a group. Keys are handled by the app.</p>`,
      `<button class="tiny" id="jCancel">Cancel</button><button class="primary" id="jGo" disabled>Join group</button>`);
    $("#jCancel").onclick = closeModal;
    $("#joinSearch").oninput = (e) => renderList(e.target.value);
    renderList("");

    $("#jGo").onclick = async () => {
      if (!state.me) return identityModal();
      if (!selected) return toast("Select a group first", true);
      if (state.groups.some((g) => g.id === selected)) {
        closeModal(); await selectGroup(selected); toast("Group opened"); return;
      }
      const body = { handle: state.me };
      try {
        await api(`/api/groups/${selected}/join`, { method: "POST", body: JSON.stringify(body) });
        await loadState(); closeModal(); await selectGroup(selected); toast("Joined; vault key wrapped");
      } catch (e) { toast(e.message, true); }
    };
  }

  // ---- feed --------------------------------------------------------------
  function linkify(text) {
    const escaped = esc(text);
    return escaped.replace(/(https?:\/\/[^\s<]+)/g, (raw) => {
      const clean = raw.replace(/[.,;)]+$/, "");
      return `<a href="${esc(clean)}" target="_blank" rel="noopener noreferrer">${esc(clean)}</a>`;
    });
  }

  function providerEmbed(raw) {
    let u;
    try { u = new URL(raw.replace(/[.,;)]+$/, "")); } catch { return null; }
    if (u.protocol !== "https:") return null;
    const host = u.hostname.replace(/^www\./, "").toLowerCase();
    const path = u.pathname;
    const frame = (src, title, provider, cls = "", ytId = "") => `<div class="embed ${cls}">
      <div class="embed-head"><span class="embed-provider">${provider}</span>${ytId ? `<button class="embed-alt" data-yt="${ytId}">Privacy player</button>` : ""}<a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">Open on ${provider} ↗</a></div>
      <div class="embed-frame"><iframe src="${esc(src)}" title="${esc(title)}" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"></iframe></div>
    </div>`;

    if (host === "youtu.be") {
      const id = path.split("/").filter(Boolean)[0] || "";
      if (/^[A-Za-z0-9_-]{6,20}$/.test(id)) {
        return frame(`https://www.youtube.com/embed/${id}?rel=0&playsinline=1`, "YouTube video", "YouTube", "", id);
      }
    }
    if (["youtube.com", "m.youtube.com", "youtube-nocookie.com"].includes(host)) {
      let id = u.searchParams.get("v") || "";
      const m = path.match(/^\/(?:shorts|embed|live)\/([A-Za-z0-9_-]{6,20})/);
      if (m) id = m[1];
      if (/^[A-Za-z0-9_-]{6,20}$/.test(id)) {
        return frame(`https://www.youtube.com/embed/${id}?rel=0&playsinline=1`, "YouTube video", "YouTube", "", id);
      }
    }
    if (host === "drive.google.com") {
      const m = path.match(/\/file\/d\/([A-Za-z0-9_-]{10,})/);
      const id = m ? m[1] : (u.searchParams.get("id") || "");
      if (/^[A-Za-z0-9_-]{10,}$/.test(id)) {
        return frame(`https://drive.google.com/file/d/${id}/preview`, "Google Drive video", "Google Drive", "gdrive");
      }
    }
    if (host === "tiktok.com" || host === "m.tiktok.com") {
      const m = path.match(/\/video\/(\d{6,25})/);
      if (m) return frame(`https://www.tiktok.com/embed/v2/${m[1]}`, "TikTok video", "TikTok", "tiktok");
    }
    return null;
  }

  function stripEmbeddedUrls(text) {
    return String(text || "")
      .replace(/https?:\/\/[^\s<]+/g, (raw) => providerEmbed(raw) ? "" : raw)
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function mediaEmbeds(text) {
    const urls = [...String(text || "").matchAll(/https?:\/\/[^\s<]+/g)].map((m) => m[0]);
    const out = [];
    const seen = new Set();
    for (const raw of urls) {
      const html = providerEmbed(raw);
      if (!html) continue;
      const key = raw.replace(/[.,;)]+$/, "");
      if (seen.has(key)) continue;
      seen.add(key); out.push(html);
      if (out.length >= 2) break;
    }
    return out.length ? `<div class="embeds">${out.join("")}</div>` : "";
  }

  function renderFeed() {
    const el = $("#feed");
    let rows = state.events.filter((e) => e.type === "post");
    const q = state.q.trim().toLowerCase();
    if (state.shortsOnly) rows = rows.filter(isShortPost);
    if (q) rows = rows.filter((e) => {
      const plat = (e.payload?.platforms || []).map((id) => state.platforms.find((p) => p.id === id)?.name || id).join(" ");
      return [e.payload?.text || "", nameFor(e.author), state.group?.name || "", plat].join(" ").toLowerCase().includes(q);
    });
    const sorted = [...rows].sort((a, b) => {
      if (state.sort === "top") return score(b) - score(a);
      if (state.sort === "new") return (b.seq || 0) - (a.seq || 0);
      return (b.ts || "").localeCompare(a.ts || "");
    });
    if (!sorted.length) {
      el.innerHTML = `<div class="empty glass">${state.shortsOnly ? "No shorts yet. Post a TikTok or YouTube Shorts link." : state.group ? "No posts yet. Start the thread." : "Select or create a group to see its feed."}</div>`;
      return;
    }
    el.innerHTML = sorted.map((e) => {
      const p = e.payload || {};
      const text = p.text || "";
      const display = stripEmbeddedUrls(text);
      const parts = display.split("\n");
      const title = (parts[0] || "").slice(0, 180);
      const body = parts.slice(1).join("\n").trim();
      const key = `${state.gid}:${e.seq}`;
      const v = state.votes[key] || 0;
      const tag = p.encrypted ? `<span class="tag enc">vault-encrypted</span>` : `<span class="tag">signed group</span>`;
      return `<article class="post glass" data-seq="${e.seq}">
        <div class="vote">
          <button class="up ${v === 1 ? "active" : ""}" data-vote="1" aria-label="Upvote">▲</button>
          <span class="score">${score(e)}</span>
          <button class="down ${v === -1 ? "active" : ""}" data-vote="-1" aria-label="Downvote">▼</button>
        </div>
        <div class="post-main">
          <div class="post-meta">t/${esc(state.group?.name || "group")} · <b>u/${esc(nameFor(e.author))}</b> · ${esc(rel(e.ts))} ${tag}${platformTags(p)}</div>
          <div class="post-title">${esc(title || "Video")}</div>
          ${body ? `<div class="post-body">${linkify(body)}</div>` : ""}
          ${mediaEmbeds(text)}
          <div class="post-actions">
            <button data-act="reply">Reply</button>
            <button data-act="copy">Copy</button>
            <button data-act="native">Native share</button>
          </div>
        </div>
      </article>`;
    }).join("");
    $$("#feed [data-yt]").forEach((b) => b.onclick = () => {
      const id = b.dataset.yt;
      const frame = b.closest(".embed")?.querySelector("iframe");
      if (frame && /^[A-Za-z0-9_-]{6,20}$/.test(id)) {
        frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`;
        b.textContent = "Privacy player";
      }
    });
    $$("#feed .post").forEach((node) => {
      const seq = Number(node.dataset.seq);
      const ev = state.events.find((e) => e.seq === seq && e.type === "post");
      $$("[data-vote]", node).forEach((b) => b.onclick = () => vote(seq, Number(b.dataset.vote), ev));
      const copyBtn = node.querySelector("[data-act=copy]");
      const replyBtn = node.querySelector("[data-act=reply]");
      const nativeBtn = node.querySelector("[data-act=native]");
      if (copyBtn) copyBtn.onclick = () => copy(ev?.payload?.text || "");
      if (replyBtn) replyBtn.onclick = () => toast("Threads are the next pane; the post is signed and ready.");
      if (nativeBtn) nativeBtn.onclick = () => { $("#postText").value = ev?.payload?.text || ""; state.selected = new Set(ev?.payload?.platforms || []); renderPlatformRow(); setMode("native"); openNative(); };
    });
  }

  function platformTags(p) {
    return (p.platforms || []).map((id) => {
      const pl = state.platforms.find((x) => x.id === id);
      if (!pl) return "";
      const c = PLATFORM_COLOR[id] || "#D3E2EE";
      return `<span class="tag plat" style="--pc:${c}" title="${esc(pl?.name || id)}">for ${esc(pl?.name || id)}</span>`;
    }).join("");
  }

  function isShortPost(e) {
    const t = String(e.payload?.text || "").toLowerCase();
    return /tiktok\.com\/|youtube\.com\/shorts\//.test(t);
  }

  function score(e) {
    const key = `${state.gid}:${e.seq}`;
    const v = state.votes[key] || 0;
    return v > 0 ? 1 : v < 0 ? -1 : 0;
  }

  function vote(seq, dir) {
    const key = `${state.gid}:${seq}`;
    const cur = state.votes[key] || 0;
    state.votes[key] = cur === dir ? 0 : dir;
    LS.set("tacops.votes", state.votes);
    renderFeed();
  }

  // ---- composer / modes ---------------------------------------------------
  function setMode(mode) {
    state.mode = mode;
    $$(".seg button").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
    $("#modePill").textContent = mode === "native" ? "NATIVE" : "LOCAL · ENCRYPTED";
    $("#postBtn").textContent = mode === "native" ? "Open native composer" : "Post locally";
    $("#composeHint").textContent = mode === "native"
      ? "Nothing is posted to the group. The platform's own composer opens; you press send there."
      : "Posts locally as a native-style card, sealed in the group and marked for the selected platforms.";
    $("#platformRow").style.opacity = "1";
    $$("#platformRow .chip").forEach((c) => { c.disabled = false; });
  }

  function renderPlatformRow() {
    $("#platformRow").innerHTML = state.platforms.map((p) => `
      <button class="chip ${state.selected.has(p.id) ? "on" : ""}" data-pid="${p.id}" style="--pc:${PLATFORM_COLOR[p.id] || "#D3E2EE"}" title="${esc(p.note)}">
        <span class="sq" style="color:${PLATFORM_COLOR[p.id] || "#F4EFE6"}"></span>${esc(p.name)}
      </button>`).join("");
    $$("#platformRow .chip").forEach((b) => b.onclick = () => {
      const id = b.dataset.pid;
      state.selected.has(id) ? state.selected.delete(id) : state.selected.add(id);
      LS.set("tacops.platforms", [...state.selected]);
      const last = [...state.selected].pop();
      applyScene(last || "tacops");
      renderPlatformRow(); setMode(state.mode);
    });
    setMode(state.mode);
  }

  function shareUrl(p, text, title, url) {
    if (!p.share) return null;
    return p.share.replace("{text}", encodeURIComponent(text)).replace("{title}", encodeURIComponent(title)).replace("{url}", encodeURIComponent(url));
  }

  function openNative() {
    const text = ($("#postText").value || "").trim();
    if (!text) return toast("Write something first", true);
    const chosen = state.platforms.filter((p) => state.selected.has(p.id));
    if (!chosen.length) return toast("Choose at least one platform", true);
    const url = `${location.origin}/tacops${state.gid ? `?g=${state.gid}` : ""}`;
    const title = text.split("\n")[0].slice(0, 120);
    const body = chosen.map((p) => `<div class="plat"><div class="platform-logo" style="background:${PLATFORM_COLOR[p.id] || "#F4EFE6"}">${PLATFORM_MARK[p.id] || "?"}</div><div><div class="pname">${esc(p.name)}</div><div class="pmeta">${p.share ? "opens the platform composer" : "no native text post — copy caption"}</div></div><button class="plink" data-open="${p.id}">${p.share ? "Open" : "Copy"}</button></div>`).join("");
    openModal("Native composer",
      `<p>These open the platform's own surface. TacOps does not post to your page for you.</p>${body}
       <p class="mono">Group link: ${esc(url)}</p>`,
      `<button class="tiny" id="nCopy">Copy caption</button><button class="primary" id="nClose">Done</button>`);
    $("#nClose").onclick = closeModal;
    $("#nCopy").onclick = () => copy(text);
    $$("#modalBody [data-open]").forEach((b) => b.onclick = () => {
      const p = chosen.find((x) => x.id === b.dataset.open);
      const u = shareUrl(p, text, title, url);
      if (u) window.open(u, "_blank", "noopener,noreferrer");
      else copy(text).then(() => toast(`Caption copied for ${p.name}`));
    });
  }

  async function submitPost() {
    const text = ($("#postText").value || "").trim();
    if (!text) return toast("Write something first", true);
    if (state.mode === "native") return openNative();
    if (!state.gid) return toast("Select a group first", true);
    if (!state.me) return identityModal();
    const btn = $("#postBtn"); btn.disabled = true;
    try {
      await api(`/api/groups/${state.gid}/post`, { method: "POST", body: JSON.stringify({ handle: state.me, text, platforms: [...state.selected] }) });
      $("#postText").value = "";
      await selectGroup(state.gid);
      toast("Posted locally to the encrypted group");
    } catch (e) { toast(e.message, true); }
    finally { btn.disabled = false; }
  }

  async function draft() {
    const text = ($("#postText").value || "").trim();
    if (!state.gid) return toast("Select a group first", true);
    try {
      const d = await api("/api/agent/draft", { method: "POST", body: JSON.stringify({ handle: state.me, group: state.gid, mode: "draft", text }) });
      $("#postText").value = d.text || "";
      toast("Draft inserted — edit before posting");
    } catch (e) { toast(`Commander offline: ${e.message}`, true); }
  }

  // ---- vault / relay / platforms -----------------------------------------
  function renderVault() {
    const v = state.vault;
    $("#vaultPill").textContent = v?.ready ? "ready" : "init on post";
    $("#vaultPill").className = `pill ${v?.ready ? "ok" : "warn"}`;
    $("#vaultAlg").textContent = v?.alg || "—";
    $("#vaultFp").textContent = v?.fingerprint || "—";
    $("#vaultMembers").textContent = v?.members ?? 0;
    $("#vaultEpoch").textContent = v?.epoch ?? "—";
    $("#vaultLine").textContent = v?.ready ? `vault · ${v.fingerprint.slice(0, 12)}… · ${v.members} key${v.members === 1 ? "" : "s"}` : "vault · initializes on first post";
  }

  function renderPlatformList() {
    const linked = Object.keys(state.cover).length;
    $("#coverCount").textContent = `${linked} linked`;
    $("#coverCount").className = `pill ${linked ? "ok" : ""}`;
    $("#platformList").innerHTML = state.platforms.map((p) => {
      const c = state.cover[p.id];
      return `<div class="plat">
        <div class="platform-logo" style="background:${PLATFORM_COLOR[p.id] || "#F4EFE6"}">${PLATFORM_MARK[p.id] || "?"}</div>
        <div><div class="pname">${esc(p.name)}</div><div class="pmeta">${c ? `cover: ${esc(c.handle)}` : p.oauth_ready ? "API publish ready" : "native share ready"}</div></div>
        <button class="plink" data-cover="${p.id}">${c ? "Edit" : "Link"}</button>
      </div>`;
    }).join("");
    $$("#platformList [data-cover]").forEach((b) => b.onclick = () => coverModal(state.platforms.find((p) => p.id === b.dataset.cover)));
  }

  function coverModal(p) {
    applyScene(p.id);
    const cur = state.cover[p.id]?.handle || "";
    openModal(`Link ${p.name}`,
      `<p>${esc(p.note)}</p>
       <p class="mono">API publish: ${p.oauth_ready ? "app credentials detected on this server" : `not configured — missing ${esc(p.missing.join(", "))}`}</p>
       <p>${p.share ? "Native share still opens the platform's own composer — no API key is needed for that. API auto-posting is the part waiting on OAuth." : "This platform has no native text-post intent; TacOps can copy the caption instead."}</p>
       <div class="field"><label>Cover handle (local label)</label><input id="coverH" value="${esc(cur)}" placeholder="your ${esc(p.name)} handle" autocomplete="off"></div>
       <p>This HTML build stores the label only. In the packaged app, the button opens the provider's OAuth window; TacOps never asks for the password.</p>`,
      `<button class="tiny" id="covCancel">Cancel</button><button class="primary" id="covSave">Save label</button>`);
    $("#covCancel").onclick = closeModal;
    $("#covSave").onclick = () => {
      const h = ($("#coverH").value || "").trim();
      if (!h) delete state.cover[p.id]; else state.cover[p.id] = { handle: h, at: new Date().toISOString() };
      LS.set("tacops.cover", state.cover); renderPlatformList(); closeModal(); toast(h ? `${p.name} cover linked locally` : `${p.name} unlinked`);
    };
  }

  async function relayHealth() {
    try {
      const d = await api("/api/relay/health");
      state.relay = d;
      $("#relayPill").textContent = d.ok ? "online" : "offline";
      $("#relayPill").className = `pill ${d.ok ? "ok" : "bad"}`;
    } catch {
      $("#relayPill").textContent = "offline";
      $("#relayPill").className = "pill bad";
    }
  }

  async function syncGroup() {
    if (!state.gid) return toast("Select a group first", true);
    try {
      const d = await api(`/api/groups/${state.gid}/relay/sync`, { method: "POST", body: JSON.stringify({}) });
      toast(`Relay: ${d.status || "synced"}`);
      await selectGroup(state.gid);
    } catch (e) { toast(e.message, true); }
  }

  // ---- boot --------------------------------------------------------------
  async function loadState() {
    const d = await api("/api/state");
    state.identities = d.identities || [];
    state.groups = d.groups || [];
    const saved = LS.get("tacops.handle", null);
    const pick = state.identities.some((i) => i.handle === saved) ? saved : state.identities[0]?.handle;
    if (pick) setIdentity(pick); else {
      $("#idPill").textContent = "no identity"; $("#idPill").className = "pill bad";
    }
    renderGroups();
  }

  async function boot() {
    try {
      const [p, s] = await Promise.all([api("/api/platforms"), api("/api/state")]);
      state.platforms = p.platforms || [];
      state.selected = new Set([...state.selected].filter((id) => state.platforms.some((x) => x.id === id)));
      state.identities = s.identities || [];
      applyScene(state.scene, false);
      state.groups = s.groups || [];
      const saved = LS.get("tacops.handle", null);
      const pick = state.identities.some((i) => i.handle === saved) ? saved : state.identities[0]?.handle;
      if (pick) setIdentity(pick);
      renderGroups(); renderPlatformRow(); renderPlatformList(); renderVault(); relayHealth();
      const qgid = new URL(location.href).searchParams.get("g");
      const savedG = LS.get("tacops.group", null);
      const gid = state.groups.some((g) => g.id === qgid) ? qgid : state.groups.some((g) => g.id === savedG) ? savedG : state.groups[0]?.id;
      if (gid) await selectGroup(gid);
      if (!state.me) setTimeout(() => identityModal(), 450);
    } catch (e) {
      toast(`Cannot reach local Commons server: ${e.message}`, true);
      $("#feed").innerHTML = `<div class="empty glass">The local server is not answering. Start <code>python server.py</code> in the group-social folder.</div>`;
    }
  }

  function sceneModal() {
    const opts = [{ id: "tacops", name: "TacOps", color: "#D3E2EE" }, ...state.platforms.map((p) => ({ id: p.id, name: p.name, color: PLATFORM_COLOR[p.id] }))];
    openModal("App settings · scene",
      `<p>TacOps is the default scene. Select a service and the glass holds that tint across reloads.</p>
       <div class="scene-grid">${opts.map((o) => `<button class="scene-opt ${state.scene === o.id ? "on" : ""}" data-scene="${o.id}" style="--pc:${o.color}"><span class="scene-dot"></span><span>${esc(o.name)}</span></button>`).join("")}</div>`,
      `<button class="primary" id="sceneDone">Done</button>`);
    $("#sceneDone").onclick = closeModal;
    $$("#modalBody [data-scene]").forEach((b) => b.onclick = () => {
      const id = b.dataset.scene;
      applyScene(id, true);
      $$("#modalBody [data-scene]").forEach((x) => x.classList.toggle("on", x === b));
      toast(`${id === "tacops" ? "TacOps" : state.platforms.find((p) => p.id === id)?.name || id} scene saved`);
    });
  }

  // ---- events ------------------------------------------------------------
  $("#modalClose").onclick = closeModal;
  $("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });
  $("#newIdBtn").onclick = () => identityModal("create");
  $("#switchBtn").onclick = () => identityModal("switch");
  $("#newGroupBtn").onclick = groupModal;
  $("#joinBtn").onclick = joinModal;
  $("#accessBtn").onclick = groupAccessModal;
  $("#rotateBtn").onclick = async () => {
    if (!state.gid) return toast("Select a group first", true);
    if (!state.me) return identityModal();
    try {
      const d = await api(`/api/groups/${state.gid}/rotate`, { method: "POST", body: JSON.stringify({ handle: state.me }) });
      await selectGroup(state.gid);
      toast(`Group key rotated to epoch ${d.vault?.epoch ?? "?"}`);
    } catch (e) { toast(e.message, true); }
  };
  $("#removeBtn").onclick = removeGroupModal;
  $("#syncBtn").onclick = syncGroup;
  $("#refreshBtn").onclick = async () => { await loadState(); if (state.gid) await selectGroup(state.gid); toast("Refreshed"); };
  $("#shortsBtn").onclick = () => { state.shortsOnly = !state.shortsOnly; $("#shortsBtn").classList.toggle("active", state.shortsOnly); renderFeed(); };
  $("#postBtn").onclick = submitPost;
  $("#draftBtn").onclick = draft;
  $("#skinBtn").onclick = () => { applySkin(state.skin === "reddit" ? "glass" : "reddit", true); toast(`${state.skin.toUpperCase()} dashboard`); };
  $("#scenePill").onclick = sceneModal;
  $("#helpBtn").onclick = () => openModal("How TacOps works",
    `<p><b>Cover identity.</b> You keep using the platform you already use. TacOps stores a local cover label; the packaged app opens the provider's OAuth window. It never asks for your password.</p>
     <p><b>Group mode.</b> The post is encrypted with the group key and appended to the signed group log. It is not posted to your platform pages.</p>
     <p><b>Native mode.</b> TacOps opens the platform's own composer or share surface. You press send there. Native posting is subject to each platform's rules and API approval.</p>
     <p><b>Vault.</b> The group key is wrapped to each member with X25519 and a four-layer HKDF schedule, then AES-256-GCM. The server stores the group key locally for the prototype.</p>`,
    `<button class="primary" id="helpClose">Understood</button>`);
  document.addEventListener("click", (e) => { if (e.target.id === "helpClose") closeModal(); });
  $$(".sort button").forEach((b) => b.onclick = () => {
    state.sort = b.dataset.sort;
    $$(".sort button").forEach((x) => x.classList.toggle("active", x === b));
    renderFeed();
  });
  $$(".seg button").forEach((b) => b.onclick = () => setMode(b.dataset.mode));
  $("#search").addEventListener("input", (e) => { state.q = e.target.value; renderFeed(); });
  $("#postText").addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") submitPost(); });

  boot();
})();
