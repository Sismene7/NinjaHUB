/* AutoClips — comportamento da tela.
 * O htmx (htmx.min.js) troca os pedaços da página; aqui ficam avisos, atalhos de teclado,
 * modo "um por vez", menus (rejeitar, mais ações), contadores de caracteres, player, transcrição,
 * cópia de textos, escolha de episódios para cortar e tema claro/escuro. */
(function () {
  "use strict";
  const $ = (sel, el) => (el || document).querySelector(sel);
  const $$ = (sel, el) => Array.from((el || document).querySelectorAll(sel));
  const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch (_) { /* sem armazenamento */ } };
  const ler = (k) => { try { return localStorage.getItem(k); } catch (_) { return null; } };

  // ------------------------------------------------------------ avisos
  function toast(msg, tipo) {
    if (!msg) return;
    const caixa = $("#toasts");
    if (!caixa) return;
    const el = document.createElement("div");
    el.className = "toast " + (tipo || "ok");
    el.textContent = msg;
    caixa.appendChild(el);
    setTimeout(() => el.remove(), tipo === "bad" ? 8000 : 4500);
  }
  window.autoclipsToast = toast;
  document.addEventListener("toast", (e) => toast(e.detail.msg, e.detail.tipo));
  document.addEventListener("htmx:responseError", (e) => {
    const s = e.detail.xhr ? e.detail.xhr.status : "";
    toast(s === 403 ? "Ação bloqueada por segurança (pedido de fora desta tela)."
      : "Algo deu errado (erro " + s + "). Veja Ajustes → Log.", "bad");
  });
  document.addEventListener("htmx:sendError", () => toast("Sem resposta do AutoClips. Ele ainda está aberto?", "bad"));

  document.addEventListener("salvo", (e) => {
    const card = document.getElementById("corte-" + e.detail.id);
    const el = card && $(".salvo", card);
    if (!el) return;
    el.textContent = "Salvo ✓";
    el.classList.add("on");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove("on"), 1800);
  });
  document.addEventListener("vagas", (e) => {
    Object.entries(e.detail).forEach(([chave, texto]) => {
      if (chave === "elt") return;
      $$('.vaga[data-chave="' + chave + '"]').forEach((el) => { el.textContent = texto; });
    });
  });

  // ------------------------------------------------------------ menus (rejeitar, mais ações, horário)
  function fecharMenus(exceto) {
    $$("details.pop[open]").forEach((d) => { if (d !== exceto) d.open = false; });
  }
  document.addEventListener("toggle", (e) => {
    const d = e.target;
    if (!(d instanceof HTMLDetailsElement) || !d.classList.contains("pop") || !d.open) return;
    fecharMenus(d);
    const primeiro = $(".pop-menu button:not([disabled]), .pop-painel input", d);
    if (primeiro && porTeclado) primeiro.focus();
  }, true);
  document.addEventListener("click", (e) => {
    if (!e.target.closest || !e.target.closest("details.pop")) fecharMenus();
  });

  // ------------------------------------------------------------ tema (automático, claro, escuro)
  const TEMAS = ["", "light", "dark"];
  const NOME_TEMA = { "": "automático", light: "claro", dark: "escuro" };
  function mostrarTema() {
    const t = document.documentElement.dataset.theme || "";
    const el = $("#bt-tema .t-nome");
    if (el) el.textContent = "Tema: " + NOME_TEMA[t];
    const bt = $("#bt-tema");
    if (bt) bt.title = "Tema " + NOME_TEMA[t] + " (clique para trocar)";
  }
  function trocarTema() {
    const atual = document.documentElement.dataset.theme || "";
    const novo = TEMAS[(TEMAS.indexOf(atual) + 1) % TEMAS.length];
    if (novo) document.documentElement.dataset.theme = novo;
    else delete document.documentElement.dataset.theme;
    guardar("autoclips.tema", novo);
    mostrarTema();
    toast("Tema " + NOME_TEMA[novo] + ".", "ok");
  }

  // ------------------------------------------------------------ escolher episódios para cortar
  const fmtDur = (s) => {
    const m = Math.max(1, Math.round(s / 60));
    return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + String(m % 60).padStart(2, "0") + " min";
  };
  function atualizarSelecao() {
    $$("label.linha input[type=checkbox]").forEach((i) => i.closest(".linha").classList.toggle("marcada", i.checked));
    const form = $("#form-cortar");
    if (!form) return;
    const marcados = $$("input[name=ep]:checked", form);
    const n = marcados.length;
    const seg = marcados.reduce((t, i) => t + (parseFloat(i.dataset.estimativa) || 0), 0);
    $("#sel-n").textContent = n ? n + (n === 1 ? " episódio marcado" : " episódios marcados") : "Nenhum episódio marcado";
    $("#sel-t").textContent = n ? "leva uns " + fmtDur(seg) + " neste computador" : "marque os episódios na lista";
    const bt = $("#bt-cortar");
    if (bt) bt.disabled = !n;
  }

  // ------------------------------------------------------------ sub-abas e filtros que rolam (celular)
  function iniciarSeg() {
    $$(".seg").forEach((seg) => {
      const marcar = () => {
        const rola = seg.scrollWidth > seg.clientWidth + 2;
        seg.classList.toggle("rola", rola);
        seg.classList.toggle("fim", rola && seg.scrollLeft + seg.clientWidth >= seg.scrollWidth - 4);
      };
      const on = $(".on", seg);
      if (on && seg.scrollWidth > seg.clientWidth) seg.scrollLeft = on.offsetLeft - (seg.clientWidth - on.offsetWidth) / 2;
      marcar();
      seg.addEventListener("scroll", marcar, { passive: true });
      window.addEventListener("resize", marcar);
    });
  }

  // ------------------------------------------------------------ cartões de corte
  const cards = () => $$("form.corte");
  let ativoId = null;
  let porTeclado = false;
  const foco = () => document.body.classList.contains("foco");

  function ativar(card, rolar) {
    if (!card) return;
    $$(".corte.ativo").forEach((c) => c !== card && c.classList.remove("ativo"));
    card.classList.add("ativo");
    ativoId = card.dataset.corte;
    if (rolar) card.scrollIntoView({ block: "start", behavior: foco() ? "auto" : "smooth" });
    atualizarFocoNav();
  }
  const ativo = () => (ativoId && document.getElementById("corte-" + ativoId)) || null;

  function vizinho(passo) {
    const lista = cards();
    if (!lista.length) return null;
    const atual = ativo();
    const i = atual ? lista.indexOf(atual) : -1;
    if (i < 0) return lista[0];
    return lista[Math.min(lista.length - 1, Math.max(0, i + passo))];
  }

  function proximoDepois(el) {
    const lista = cards();
    return lista.find((c) => el.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING) || lista[lista.length - 1];
  }

  function atualizarFocoNav() {
    const nav = $("#foco-nav");
    if (!nav) return;
    const lista = cards();
    nav.hidden = !foco();
    const i = lista.indexOf(ativo());
    $("#foco-pos").textContent = lista.length ? (i + 1) + " de " + lista.length : "nada para revisar";
  }

  function alternarFoco(ligar) {
    const on = ligar === undefined ? !foco() : ligar;
    document.body.classList.toggle("foco", on);
    const bt = $("#bt-foco");
    if (bt) { bt.setAttribute("aria-pressed", on ? "true" : "false"); bt.classList.toggle("on", on); }
    guardar("autoclips.foco", on ? "1" : "0");
    if (on && !ativo()) ativar(cards()[0], false);
    if (on && ativo()) ativo().scrollIntoView({ block: "start" });
    atualizarFocoNav();
  }

  // contadores de caracteres e palavras
  function contar(campo) {
    const cont = campo.parentElement && $(".cont", campo.parentElement);
    if (!cont) return;
    if (campo.dataset.max) {
      const n = campo.value.length, max = parseInt(campo.dataset.max, 10);
      cont.textContent = n + "/" + max;
      cont.classList.toggle("over", n > max);
    } else if (campo.dataset.palavras) {
      const n = campo.value.trim() ? campo.value.trim().split(/\s+/).length : 0;
      cont.textContent = n + (n === 1 ? " palavra" : " palavras");
      cont.classList.toggle("over", n > parseInt(campo.dataset.palavras, 10));
    }
  }

  function conferirGancho(campo) {
    const card = campo.closest("form.corte");
    if (!card) return;
    const mudou = campo.value.trim() !== (campo.dataset.renderizado || "").trim();
    const aviso = $(".gancho-aviso", card);
    if (aviso) aviso.hidden = !mudou;
    $$("[data-aprovar]", card).forEach((b) => { b.disabled = mudou; });
  }

  function iniciar(raiz) {
    $$("[data-max], [data-palavras]", raiz).forEach(contar);
    $$("[data-gancho]", raiz).forEach(conferirGancho);
    iniciarHoverVideos(raiz);
    iniciarHslHashes(raiz);
    iniciarPreviewLegendas(raiz);
  }

  function iniciarPreviewLegendas(raiz) {
    const TEXTO = {
      padrao: ["ISSO", "MUDA", "TUDO"],
      papo_de_dono: ["ISSO", "MUDA", "TUDO"],
      hormozi: ["ISSO", "MUDA"],
      caixa_destaque: ["ISSO", "MUDA", "TUDO"],
      neon: ["ISSO", "MUDA", "TUDO"],
      minimalista: ["Isso", "muda", "tudo"],
      alto_contraste: ["ISSO", "MUDA", "TUDO"],
    };
    const render = (sel, box) => {
      const val = (sel.value || "padrao").trim() || "padrao";
      const key = TEXTO[val] ? val : "padrao";
      const [w0, w1, w2] = TEXTO[key];
      box.innerHTML = `<span class="lp-bloco" data-st="${key}"><span>${w0}</span><span class="lp-act">${w1}</span>${w2 ? `<span>${w2}</span>` : ""}</span>`;
    };
    $$('select[name="legenda_preset"]', raiz).forEach((sel) => {
      const box = $("[data-preview-legenda]", sel.closest("form, .painel, section") || document);
      if (!box) return;
      render(sel, box);
      if (sel.dataset.lpOk) return;
      sel.dataset.lpOk = "1";
      sel.addEventListener("change", () => render(sel, box));
    });
  }

  // ------------------------------------------------------------ hover video (cards 9:16) & gradiente HSL
  const prefereMenosMovimento = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function iniciarHoverVideos(raiz) {
    if (prefereMenosMovimento()) return;
    $$("video[data-hover-video]", raiz).forEach((v) => {
      if (v.dataset.hoverOk) return;
      v.dataset.hoverOk = "1";
      let mudoAntes = v.muted;
      let tocandoPorHover = false;
      const entrar = () => {
        if (!v.paused) return;
        mudoAntes = v.muted;
        v.muted = true;
        tocandoPorHover = true;
        v.classList.add("hover-playing");
        const p = v.play();
        if (p && p.catch) p.catch(() => { tocandoPorHover = false; v.classList.remove("hover-playing"); });
      };
      const sair = () => {
        v.classList.remove("hover-playing");
        if (!tocandoPorHover) return;
        tocandoPorHover = false;
        v.pause();
        v.muted = mudoAntes;
      };
      v.addEventListener("mouseenter", entrar);
      v.addEventListener("mouseleave", sair);
      v.addEventListener("click", () => { tocandoPorHover = false; v.muted = false; v.classList.remove("hover-playing"); });
    });
  }

  function hashTexto(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function iniciarHslHashes(raiz) {
    $$("[data-hsl-hash]", raiz).forEach((el) => {
      if (el.dataset.hslOk) return;
      el.dataset.hslOk = "1";
      const h = hashTexto(el.dataset.hslHash || el.textContent || "autoclips");
      const h1 = h % 360;
      const h2 = (h1 + 38 + (h % 28)) % 360;
      el.style.setProperty("--hsl-a", `hsl(${h1} 42% 24%)`);
      el.style.setProperty("--hsl-b", `hsl(${h2} 48% 14%)`);
      el.classList.add("hsl-grad");
    });
  }

  // ------------------------------------------------------------ feedback tátil (nudge + pulse)
  function nudge(el, comPulso) {
    if (!el || prefereMenosMovimento()) return;
    el.classList.remove("anim-nudge", "anim-pulse");
    void el.offsetWidth;
    el.classList.add("anim-nudge");
    if (comPulso) el.classList.add("anim-pulse");
    clearTimeout(el._nudgeT);
    el._nudgeT = setTimeout(() => el.classList.remove("anim-nudge", "anim-pulse"), 500);
  }
  window.autoclipsNudge = nudge;
  document.addEventListener("invalid", (e) => {
    const t = e.target;
    if (!(t instanceof HTMLElement)) return;
    nudge(t.closest(".omnibox, .campo, form") || t, true);
  }, true);

  // ------------------------------------------------------------ player
  function videoDe(el) { const card = el.closest(".corte, .postar-item"); return card && $("video", card); }

  function tocar(video, t) {
    if (!video) return;
    if (t !== undefined) video.currentTime = Math.max(0, t);
    video.play().catch(() => {});
  }

  document.addEventListener("play", (e) => {
    if (e.target.tagName !== "VIDEO") return;
    $$("video").forEach((v) => v !== e.target && !v.paused && v.pause());
    const card = e.target.closest("form.corte");
    if (card) ativar(card, false);
  }, true);

  // frase que está tocando, na transcrição aberta
  document.addEventListener("timeupdate", (e) => {
    const v = e.target;
    if (v.tagName !== "VIDEO") return;
    const card = v.closest("form.corte");
    if (!card) return;
    const frases = $$(".frase[data-tv]", card);
    if (!frases.length) return;
    let atual = null;
    frases.forEach((f) => { if (parseFloat(f.dataset.tv) <= v.currentTime + 0.1) atual = f; });
    frases.forEach((f) => f.classList.toggle("tocando", f === atual));
  }, true);

  // ------------------------------------------------------------ transcrição: novo início/fim
  const fmtT = (s) => {
    s = Math.max(0, Math.round(s));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(sec).padStart(2, "0");
  };

  function marcarTrecho(btn) {
    const tr = btn.closest(".transcricao");
    const frase = btn.closest(".frase");
    if (btn.dataset.marcar === "inicio") tr.dataset.novoIni = frase.dataset.ini;
    else if (btn.dataset.marcar === "fim") tr.dataset.novoFim = frase.dataset.fim;
    else if (btn.dataset.marcar === "excluir") {
      const exc = frase.classList.toggle("excluida");
      btn.textContent = exc ? "restaurar" : "cortar";
    }
    const ini = parseFloat(tr.dataset.novoIni !== undefined ? tr.dataset.novoIni : tr.dataset.ini);
    const fim = parseFloat(tr.dataset.novoFim !== undefined ? tr.dataset.novoFim : tr.dataset.fim);
    const excluidos = [];
    let durExc = 0;
    $$(".frase", tr).forEach((f) => {
      const a = parseFloat(f.dataset.ini), b = parseFloat(f.dataset.fim);
      const dentro = b > ini && a < fim;
      f.classList.toggle("no-novo", dentro);
      f.classList.toggle("novo-ini", Math.abs(a - ini) < 0.01);
      f.classList.toggle("novo-fim", Math.abs(b - fim) < 0.01);
      if (dentro && f.classList.contains("excluida")) {
        excluidos.push([a, b]);
        durExc += Math.max(0, Math.min(b, fim) - Math.max(a, ini));
      }
    });
    const box = $(".novo-trecho", tr);
    box.hidden = false;
    $("[name=inicio]", box).value = ini;
    $("[name=fim]", box).value = fim;
    const excInp = $("[name=excluir]", box);
    if (excInp) excInp.value = JSON.stringify(excluidos);
    const dur = fim - ini - durExc, max = parseFloat(tr.dataset.max);
    let txt = fmtT(ini) + " → " + fmtT(fim) + " (" + (dur >= 60 ? fmtT(dur) : Math.round(dur) + " s") + ")";
    if (excluidos.length) txt += " · " + excluidos.length + (excluidos.length === 1 ? " corte no meio" : " cortes no meio");
    let ok = dur >= 10;
    if (dur <= 0) txt = "o fim precisa vir depois do começo";
    else if (dur < 10) txt += " · curto demais";
    else if (dur > max + 1) { txt += " · passa do máximo de " + fmtT(max); ok = false; }
    $(".nt-txt", box).textContent = txt;
    $("[data-enviar-trecho]", box).disabled = !ok || dur <= 0;
  }

  function cancelarTrecho(btn) {
    const tr = btn.closest(".transcricao");
    delete tr.dataset.novoIni;
    delete tr.dataset.novoFim;
    $$(".frase", tr).forEach((f) => {
      f.classList.remove("no-novo", "novo-ini", "novo-fim", "excluida");
      const b = $('[data-marcar="excluir"]', f);
      if (b) b.textContent = "cortar";
    });
    const box = $(".novo-trecho", tr);
    const excInp = $("[name=excluir]", box);
    if (excInp) excInp.value = "";
    box.hidden = true;
  }

  // ------------------------------------------------------------ cliques
  async function copiar(texto, botao) {
    try {
      await navigator.clipboard.writeText(texto);
    } catch (_) {
      const t = document.createElement("textarea");
      t.value = texto; document.body.appendChild(t); t.select();
      document.execCommand("copy"); t.remove();
    }
    if (botao) {
      const antes = botao.innerHTML;
      botao.textContent = "Copiado ✓";
      setTimeout(() => { botao.innerHTML = antes; }, 1500);
    }
  }

  document.addEventListener("click", (e) => {
    const card = e.target.closest && e.target.closest("form.corte");
    if (card) ativar(card, false);
    const el = e.target.closest && e.target.closest("button, [data-tv] .txt, a");
    if (!el) return;

    if (el.dataset.launcher !== undefined) {
      const form = el.closest("#form-link");
      if (!form) return;
      $$("[data-launcher]", form).forEach((b) => b.classList.toggle("on", b === el));
      const selN = $("[name=nicho]", form), selLeg = $("[name=legenda_preset]", form),
            selLay = $("[name=layout]", form), inpPl = $("[name=plataformas]", form);
      if (selN && el.dataset.nicho) selN.value = el.dataset.nicho;
      if (selLeg && el.dataset.legenda !== undefined) {
        selLeg.value = el.dataset.legenda;
        selLeg.dispatchEvent(new Event("change"));
      }
      if (selLay && el.dataset.layout !== undefined) selLay.value = el.dataset.layout;
      if (inpPl && el.dataset.plataformas !== undefined) inpPl.value = el.dataset.plataformas;
      nudge(form, true);
      const urlInp = $("#link-url", form);
      if (urlInp) urlInp.focus();
      toast("Launcher “" + el.textContent.trim() + "” aplicado.", "ok");
      return;
    }

    if (el.dataset.video) {
      const v = videoDe(el);
      if (!v) return;
      if (el.dataset.video === "inicio") tocar(v, 0);
      else tocar(v, (v.duration || 8) - 8);
    } else if (el.dataset.vel) {
      const v = videoDe(el);
      if (v) v.playbackRate = parseFloat(el.dataset.vel);
      $$("[data-vel]", el.parentElement).forEach((b) => b.classList.toggle("on", b === el));
    } else if (el.dataset.aba) {
      const caixa = el.closest(".conteudo");
      $$("[data-aba]", caixa).forEach((b) => b.setAttribute("aria-selected", b === el ? "true" : "false"));
      $$("[data-painel]", caixa).forEach((p) => { p.hidden = p.dataset.painel !== el.dataset.aba; });
    } else if (el.dataset.confirmar !== undefined) {
      const nomes = card ? $$("input[name=plat]:checked", card).map((i) => i.dataset.nome) : [];
      const msg = el.dataset.confirmar || ("Publicar agora" + (nomes.length ? " no " + nomes.join(" e no ") : "") + "?");
      if (!window.confirm(msg)) { e.preventDefault(); e.stopImmediatePropagation(); }
    } else if (el.dataset.usar) {
      // opção de título/gancho da IA: troca o texto do campo (e salva sozinho)
      const campo = $(el.dataset.usar);
      if (campo) {
        campo.value = el.dataset.valor;
        campo.dispatchEvent(new Event("input", { bubbles: true }));
        campo.dispatchEvent(new Event("change", { bubbles: true }));
        campo.focus();
      }
    } else if (el.dataset.marcar) {
      marcarTrecho(el);
    } else if (el.dataset.cancelarTrecho !== undefined) {
      cancelarTrecho(el);
    } else if (el.matches("[data-tv] .txt")) {
      tocar(videoDe(el), parseFloat(el.closest("[data-tv]").dataset.tv));
    } else if (el.dataset.copiar) {
      const alvo = $(el.dataset.copiar);
      if (alvo) copiar(alvo.value !== undefined && alvo.tagName === "TEXTAREA" ? alvo.value : alvo.textContent, el);
    } else if (el.dataset.ajuda !== undefined) {
      const d = $("#ajuda");
      if (d && d.showModal) d.showModal();
    } else if (el.id === "bt-foco") {
      alternarFoco();
    } else if (el.id === "bt-foco-sair") {
      alternarFoco(false);
    } else if (el.id === "bt-tema") {
      trocarTema();
    } else if (el.dataset.nav) {
      porTeclado = true;
      ativar(vizinho(parseInt(el.dataset.nav, 10)), true);
    }
  }, true);

  document.addEventListener("input", (e) => {
    const c = e.target;
    if (c.dataset.max || c.dataset.palavras) contar(c);
    if (c.dataset.gancho !== undefined) conferirGancho(c);
  });
  document.addEventListener("change", (e) => {
    if (e.target.matches && e.target.matches("label.linha input[type=checkbox]")) atualizarSelecao();
  });

  document.addEventListener("focusin", (e) => {
    const card = e.target.closest && e.target.closest("form.corte");
    if (card) ativar(card, false);
  });

  // ------------------------------------------------------------ teclado
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    const digitando = t.matches && t.matches("input, textarea, select, [contenteditable]");
    if (digitando) {
      if (e.key === "Escape") t.blur();
      // Enter num campo de texto salva (não aprova o corte sem querer)
      if (e.key === "Enter" && t.matches("input[type=text], input[type=url]") && t.closest("form.corte")) {
        e.preventDefault();
        t.dispatchEvent(new Event("change", { bubbles: true }));
      }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const menu = $("details.pop[open]");
    if (menu && e.key === "Escape") { const sm = $("summary", menu); menu.open = false; if (sm) sm.focus(); return; }
    if (menu && /^[1-9]$/.test(e.key) && menu.classList.contains("rejeitar")) {
      const b = $$(".pop-menu button[value^='rejeitar:']", menu)[parseInt(e.key, 10) - 1];
      if (b) { e.preventDefault(); b.click(); }
      return;
    }
    // o próprio vídeo, botões e links já tratam Espaço, Enter e setas
    if (t.tagName === "VIDEO" && (e.key === " " || e.key.startsWith("Arrow"))) return;
    if (t.matches && t.matches("button, a, summary") && (e.key === " " || e.key === "Enter")) return;
    const card = ativo();
    const v = card && $("video", card);
    const k = e.key;
    if (k === "?") { const d = $("#ajuda"); if (d && d.showModal) d.showModal(); return; }
    if (!cards().length) return;
    porTeclado = true;
    if (k === "j" || (foco() && k === "ArrowRight")) { e.preventDefault(); ativar(vizinho(1), true); }
    else if (k === "k" || (foco() && k === "ArrowLeft")) { e.preventDefault(); ativar(vizinho(-1), true); }
    else if (k === "o") alternarFoco();
    else if (!card) return;
    else if (k === " ") { if (v) { e.preventDefault(); v.paused ? tocar(v) : v.pause(); } }
    else if (k === "i") tocar(v, 0);
    else if (k === "f") { if (v) tocar(v, (v.duration || 8) - 8); }
    else if (k === "1" || k === "2" || k === "3") {
      const b = $('[data-vel="' + { 1: "1", 2: "1.5", 3: "2" }[k] + '"]', card);
      if (b) b.click();
    } else if (k === "e") { e.preventDefault(); const c = $("input[name=titulo_youtube]", card); if (c) c.focus(); }
    else if (k === "a") {
      const b = $("button[value=aprovar]", card);
      if (b && b.disabled) toast("Aprovar está bloqueado: o gancho mudou e o vídeo precisa ser refeito.", "warn");
      else if (b) b.click();
    } else if (k === "r") {
      const d = $("details.rejeitar", card);
      if (d) { e.preventDefault(); d.open = true; }
    }
  });

  // ------------------------------------------------------------ conteúdo novo (htmx)
  document.addEventListener("htmx:load", (e) => {
    const el = e.detail.elt || e.target;
    if (!(el instanceof Element)) return;
    iniciar(el);
    // o corte ativo virou "aprovado"/"rejeitado": passa para o próximo
    if (el.dataset && el.dataset.corte && !el.matches("form.corte") && el.dataset.corte === ativoId) {
      const prox = proximoDepois(el);
      if (prox) ativar(prox, foco() || porTeclado);
      else atualizarFocoNav();
    } else if (el.matches && el.matches("form.corte") && el.dataset.corte === ativoId) {
      el.classList.add("ativo");
    }
    if (el.id === "status") {
      const main = $("main[data-ultimo]");
      const aviso = $("#novos");
      if (main && aviso && parseInt(el.dataset.ultimo || "0", 10) > parseInt(main.dataset.ultimo || "0", 10)) aviso.hidden = false;
      const n = parseInt(el.dataset.revisar || "0", 10);
      document.title = (n ? "(" + n + ") " : "") + "AutoClips";
    }
    porTeclado = false;
  });

  // ------------------------------------------------------------ log
  function iniciarLog() {
    const caixa = $("#log");
    if (!caixa) return;
    const noFim = () => caixa.scrollHeight - caixa.scrollTop - caixa.clientHeight < 40;
    caixa.scrollTop = caixa.scrollHeight;
    const auto = $("#log-auto");
    setInterval(async () => {
      if (!auto || !auto.checked || document.hidden) return;
      const estavaNoFim = noFim();
      try {
        const r = await fetch(caixa.dataset.url, { headers: { "HX-Request": "true" } });
        if (r.ok) caixa.innerHTML = await r.text();
        if (estavaNoFim) caixa.scrollTop = caixa.scrollHeight;
      } catch (_) { /* tenta de novo no próximo ciclo */ }
    }, 5000);
  }

  // ------------------------------------------------------------ command palette (Ctrl+K / ⌘K)
  function iniciarCmdk() {
    const dlg = $("#cmdk");
    const inp = $("#cmdk-input");
    const lista = $("#cmdk-lista");
    const bt = $("#bt-cmdk");
    if (!dlg || !inp || !lista) return;

    const ROTAS = [
      { titulo: "Revisar", sub: "Cortes aguardando decisão", href: "/" },
      { titulo: "Cortar", sub: "Episódios e link do YouTube", href: "/cortar" },
      { titulo: "Cortar · Ao vivo", sub: "Monitorar lives (YouTube, Twitch, Kick)", href: "/cortar/lives" },
      { titulo: "Cortar · Compilado", sub: "Juntar falas de uma pessoa", href: "/compilado" },
      { titulo: "Dark · Novo vídeo", sub: "Criar roteiro com IA", href: "/dark" },
      { titulo: "Dark · Roteiros", sub: "Revisar roteiros gerados", href: "/dark/roteiros" },
      { titulo: "Dark · Revisar vídeos", sub: "Assistir vídeos produzidos", href: "/dark/revisar" },
      { titulo: "Postar", sub: "Fila e publicação manual", href: "/postar" },
      { titulo: "Resultados", sub: "Métricas e desempenho", href: "/resultados" },
      { titulo: "Ajustes", sub: "Canais, horários e podcasts", href: "/ajustes" },
      { titulo: "Ajustes · Log", sub: "Histórico do sistema", href: "/ajustes/log" },
    ];

    let itensVisiveis = [];
    let indice = 0;

    function coletarItens() {
      const itens = ROTAS.map((r) => ({ ...r, tipo: "rota" }));
      itens.push({
        titulo: "Alternar tema",
        sub: "Claro, escuro ou automático",
        tipo: "acao",
        exec: () => trocarTema(),
      });
      if ($("#bt-foco")) {
        itens.push({
          titulo: "Alternar modo foco",
          sub: "Revisar um corte por vez (O)",
          tipo: "acao",
          exec: () => alternarFoco(),
        });
      }
      if ($("#ajuda")) {
        itens.push({
          titulo: "Atalhos de teclado",
          sub: "Abrir lista de atalhos (?)",
          tipo: "acao",
          exec: () => { const d = $("#ajuda"); if (d && d.showModal) d.showModal(); },
        });
      }
      $$("form.corte").forEach((c) => {
        const tit = ($("input[name=titulo_youtube]", c)?.value || $("input[name=gancho]", c)?.value || "").trim();
        if (tit) itens.push({ titulo: tit, sub: "Corte #" + c.dataset.corte, tipo: "el", el: c });
      });
      $$(".linhas .linha").forEach((l) => {
        const tit = ($("b", l)?.textContent || "").trim();
        if (tit) itens.push({ titulo: tit, sub: "Item nesta página", tipo: "el", el: l });
      });
      return itens;
    }

    function render(q) {
      const termo = (q || "").trim().toLowerCase();
      const todos = coletarItens();
      itensVisiveis = (termo
        ? todos.filter((it) => (it.titulo + " " + (it.sub || "")).toLowerCase().includes(termo))
        : todos
      ).slice(0, 14);
      indice = Math.min(indice, Math.max(0, itensVisiveis.length - 1));

      if (!itensVisiveis.length) {
        lista.innerHTML = '<div class="cmdk-vazio">Nenhum resultado para “' + termo.replace(/[&<>"]/g, "") + '”.</div>';
        return;
      }
      lista.innerHTML = "";
      itensVisiveis.forEach((it, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "cmdk-item" + (i === indice ? " on" : "");
        b.setAttribute("role", "option");
        b.setAttribute("aria-selected", i === indice ? "true" : "false");
        const t = document.createElement("span");
        t.textContent = it.titulo;
        const s = document.createElement("span");
        s.className = "cmdk-sub";
        s.textContent = it.sub || "";
        b.append(t, s);
        b.addEventListener("click", () => executar(it));
        lista.appendChild(b);
      });
    }

    function executar(it) {
      if (!it) return;
      dlg.close();
      if (it.tipo === "rota") location.href = it.href;
      else if (it.tipo === "acao" && it.exec) it.exec();
      else if (it.tipo === "el" && it.el) {
        it.el.scrollIntoView({ behavior: "smooth", block: "center" });
        nudge(it.el, true);
      }
    }

    function abrir() {
      if (dlg.open) { dlg.close(); return; }
      inp.value = "";
      indice = 0;
      render("");
      dlg.showModal();
      inp.focus();
    }

    if (bt) bt.addEventListener("click", abrir);
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    inp.addEventListener("input", () => { indice = 0; render(inp.value); });
    inp.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (itensVisiveis.length) { indice = (indice + 1) % itensVisiveis.length; render(inp.value); }
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (itensVisiveis.length) { indice = (indice - 1 + itensVisiveis.length) % itensVisiveis.length; render(inp.value); }
      } else if (e.key === "Enter") {
        e.preventDefault();
        executar(itensVisiveis[indice]);
      }
    });
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        abrir();
      }
    });
  }

  // ------------------------------------------------------------ começo
  document.addEventListener("DOMContentLoaded", () => {
    iniciar(document);
    iniciarLog();
    mostrarTema();
    atualizarSelecao();
    iniciarSeg();
    iniciarCmdk();
    if (cards().length) {
      ativar(cards()[0], false);
      if (ler("autoclips.foco") === "1") alternarFoco(true);
    }
  });
})();
