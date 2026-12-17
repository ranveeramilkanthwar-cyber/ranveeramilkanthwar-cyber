(function () {
  const els = {
    langSelect: document.getElementById("langSelect"),
    voiceToggleBtn: document.getElementById("voiceToggleBtn"),
    bunnyStage: document.getElementById("bunnyStage"),
    moodBadge: document.getElementById("moodBadge"),
    chatLog: document.getElementById("chatLog"),
    chatForm: document.getElementById("chatForm"),
    chatInput: document.getElementById("chatInput"),
    micBtn: document.getElementById("micBtn"),
    repoList: document.getElementById("repoList"),
    modal: document.getElementById("previewModal"),
    modalMeta: document.getElementById("modalMeta"),
    modalTitle: document.getElementById("modalTitle"),
    modalDesc: document.getElementById("modalDesc"),
    modalBody: document.getElementById("modalBody"),
    modalGithubLink: document.getElementById("modalGithubLink"),
    modalLiveLink: document.getElementById("modalLiveLink"),
    modalCloseBtn: document.getElementById("modalCloseBtn"),
  };

  let model = null;
  let voiceOn = true;

  function setMood(mood, label) {
    els.bunnyStage.setAttribute("data-mood", mood);
    els.moodBadge.textContent = label;
  }

  function addMessage(sender, htmlText) {
    const div = document.createElement("div");
    div.className = `msg ${sender}`;
    div.innerHTML = htmlText;
    els.chatLog.appendChild(div);
    els.chatLog.scrollTop = els.chatLog.scrollHeight;
  }

  function currentLangObj() {
    if (!model) return { code: "en", bcp47: "en-IN", name: "English" };
    return model.languages.find((l) => l.code === els.langSelect.value) || model.languages[0];
  }

  let cachedVoices = [];
  const FEMALE_VOICE_HINTS = /female|woman|girl|zira|heera|neerja|swara|aria|jenny|sonia|samantha|victoria|karen|moira|tessa|kalpana|lekha|kyoko|haruka|yuna|xiaoxiao|huihui|alice|amelie|katja|monica|paulina|elsa|laura|helena|sabina|hedda|luciana|milena|yelena|lada|daria/i;

  function loadVoices() {
    if (!("speechSynthesis" in window)) return;
    cachedVoices = window.speechSynthesis.getVoices() || [];
  }
  if ("speechSynthesis" in window) {
    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
  }

  function pickCuteGirlVoice(bcp47) {
    if (!cachedVoices.length) loadVoices();
    const targetPrefix = (bcp47 || "en-IN").split("-")[0].toLowerCase();
    const langVoices = cachedVoices.filter((v) => v.lang && v.lang.toLowerCase().startsWith(targetPrefix));
    const exactLangFemale = langVoices.find((v) => FEMALE_VOICE_HINTS.test(v.name) && !/male\b/i.test(v.name));
    if (exactLangFemale) return exactLangFemale;
    if (langVoices.length) {
      const nonMale = langVoices.find((v) => !/\bmale\b|david|mark|george|ravi|hemant|prabhat|madhur|daniel|alex|fred|diego|jorge|thomas|hans|pavel/i.test(v.name));
      return nonMale || langVoices[0];
    }
    const anyFemale = cachedVoices.find((v) => FEMALE_VOICE_HINTS.test(v.name));
    return anyFemale || null;
  }

  function speakText(text) {
    if (!voiceOn || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const plain = text.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
      const utter = new SpeechSynthesisUtterance(plain);
      const langObj = currentLangObj();
      const targetLang = langObj.bcp47 || "en-IN";
      utter.lang = targetLang;
      const picked = pickCuteGirlVoice(targetLang);
      if (picked) utter.voice = picked;
      utter.rate = 0.96;
      utter.pitch = 1.28;
      utter.onstart = () => setMood("talk", "🗣️ Speaking...");
      utter.onend = () => setMood("idle", "✨ Ready");
      window.speechSynthesis.speak(utter);
    } catch {}
  }

  async function translateText(text, targetCode, sourceCode = "auto") {
    if (!text || targetCode === sourceCode) return text;
    try {
      const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=${encodeURIComponent(
        sourceCode
      )}&tl=${encodeURIComponent(targetCode)}&dt=t&q=${encodeURIComponent(text)}`;
      const res = await fetch(url);
      const data = await res.json();
      if (Array.isArray(data?.[0])) {
        return data[0].map((part) => part[0]).join("");
      }
    } catch {}
    return text;
  }

  function detectSmallTalk(qEn) {
    const s = qEn.toLowerCase().trim();
    if (/^(hi+|hello+|hey+|namaste|namaskar|hola|bonjour|ciao|konnichiwa|annyeong|salam|yo+|sup)\b/.test(s)) {
      return { kind: "greeting", mood: "wave", label: "👋 Waving Hello!" };
    }
    if (/(how are you|how r u|kaise ho|kasa ahes|whats up|what's up|how do you do)/.test(s)) {
      return {
        kind: "smalltalk",
        mood: "happy",
        label: "😊 Doing Lovely!",
        reply: `I'm doing great! Ready to give you specific answers about ${model.owner.name} and his ${model.stats.totalRepos} GitHub repositories.`,
      };
    }
    if (/(thank|thanks|thx|shukriya|dhanyavad|arigato|gracias)/.test(s)) {
      return {
        kind: "smalltalk",
        mood: "happy",
        label: "💖 You're Welcome!",
        reply: `You're welcome! Happy to help with anything about Ranveer or his projects.`,
      };
    }
    if (/(bye|goodbye|see ya|cya)/.test(s)) {
      return {
        kind: "smalltalk",
        mood: "wave",
        label: "👋 Bye Bye!",
        reply: `Goodbye! Have a lovely day!`,
      };
    }
    return null;
  }

  function answerRanveerQuery(qEn) {
    const q = qEn.toLowerCase();
    const o = model.owner;
    const st = model.stats;

    // 1. Check newest / latest repo query
    if (/(newest|latest|recent|new repo|last project|just built)/.test(q)) {
      const top3 = model.repos.slice(0, 3);
      return {
        mood: "happy",
        label: "🚀 Highlighting Latest!",
        html: `Ranveer's newest repository is <a href="${top3[0].url}" target="_blank">${top3[0].name}</a> (${top3[0].createdAt}, ${top3[0].language}): ${top3[0].highlights}<br/>Right after it: <b>${top3[1].name}</b> &amp; <b>${top3[2].name}</b>.`,
        plain: `Ranveer's newest repository is ${top3[0].name} built with ${top3[0].language}. ${top3[0].highlights}`,
      };
    }

    // 2. Match specific repository by name or non-stopword tokens
    const STOPWORDS = new Set(["the", "and", "for", "with", "from", "that", "this", "what", "who", "won", "how", "can", "are", "you", "his", "her", "new", "try", "app", "web", "pro"]);
    const hasWord = (text, w) => {
      if (!w || w.length < 3 || STOPWORDS.has(w)) return false;
      const esc = w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      return new RegExp(`\\b${esc}\\b`, "i").test(text);
    };

    let bestRepo = null;
    let bestScore = 0;
    for (const r of model.repos) {
      let score = 0;
      const rName = r.name.toLowerCase();
      if (q.includes(rName) && rName.length >= 4) score += 12;
      const parts = rName.split(/[-_.]/);
      for (const p of parts) {
        if (hasWord(q, p)) score += 3;
      }
      for (const kw of r.keywords || []) {
        if (hasWord(q, kw)) score += 2;
      }
      if (score > bestScore) {
        bestScore = score;
        bestRepo = r;
      }
    }

    if (bestRepo && bestScore >= 5) {
      const livePart = bestRepo.homepage ? ` · <a href="${bestRepo.homepage}" target="_blank">Live Demo ↗</a>` : "";
      return {
        mood: "talk",
        label: "📦 Explaining Repo",
        html: `<b><a href="${bestRepo.url}" target="_blank">${bestRepo.name}</a></b> (${bestRepo.language}, ${bestRepo.createdAt})${livePart}<br/>${bestRepo.highlights}`,
        plain: `${bestRepo.name} is built with ${bestRepo.language}. ${bestRepo.highlights}`,
      };
    }

    // 3. Category queries (AI, 3D/Games, Arduino/IoT, Web)
    if (/(arduino|iot|iiot|hardware|sensor|traffic|night light)/.test(q)) {
      const hw = model.repos.filter((r) => /arduino|iot|iiot|traffic|night|passkey|tracker/i.test(`${r.name} ${r.highlights}`));
      const names = hw.slice(0, 4).map((r) => `<a href="${r.url}" target="_blank">${r.name}</a>`).join(", ");
      return {
        mood: "talk",
        label: "⚡ Hardware & IoT",
        html: `Ranveer builds real Arduino &amp; IIoT hardware: ${names}. His newest is <b>arduino-traffic-light</b> with a live Web Serial telemetry dashboard!`,
        plain: `Ranveer builds Arduino and IoT projects including ${hw.slice(0, 4).map((r) => r.name).join(", ")}.`,
      };
    }
    if (/(game|3d|three\.js|arcade|brick)/.test(q)) {
      const gm = model.repos.filter((r) => /3d|game|battel|cyberrun|kinetic|guess|brick/i.test(`${r.name} ${r.highlights}`));
      const names = gm.slice(0, 4).map((r) => `<a href="${r.url}" target="_blank">${r.name}</a>`).join(", ");
      return {
        mood: "happy",
        label: "🕹️ 3D & Arcade Games",
        html: `Ranveer builds Three.js 3D &amp; webcam arcade games: ${names}, plus the Contribution Brick Breaker right above!`,
        plain: `Ranveer builds 3D and arcade games like ${gm.slice(0, 4).map((r) => r.name).join(", ")}.`,
      };
    }
    if (/(ai|ml|vision|opencv|openvino|directml|camera|agent)/.test(q)) {
      const ai = model.repos.filter((r) => /ai|cam|mouse|nivaran|foody|tracker|bunny/i.test(`${r.name} ${r.highlights}`));
      const names = ai.slice(0, 4).map((r) => `<a href="${r.url}" target="_blank">${r.name}</a>`).join(", ");
      return {
        mood: "talk",
        label: "🤖 AI & Vision Apps",
        html: `Ranveer's AI &amp; computer-vision builds include: ${names}.`,
        plain: `Ranveer's AI and computer vision projects include ${ai.slice(0, 4).map((r) => r.name).join(", ")}.`,
      };
    }

    if (/(resume|cv|education|student|college|degree|study|btech|b\.tech|internship|hire)/.test(q)) {
      return {
        mood: "happy",
        label: "🎓 IT Student Resume",
        html: `<b>${o.name}</b> is a B.Tech / B.E. Information Technology (IT) student in India (${model.stats.totalRepos} repos, ${model.stats.totalCommits || model.stats.totalContributions} commits). Open his live printable CV at <a href="https://ranveer-portfolio-mocha.vercel.app/resume" target="_blank">/resume</a>!`,
        plain: `${o.name} is a B.Tech or B.E. Information Technology student in India with ${model.stats.totalRepos} public repos. View his resume on the portfolio /resume page.`,
      };
    }

    // 4. General questions about Ranveer, skills, contact, stats, portfolio
    if (/(ranv[ei]+r|रणवीर|रणबीर|रनवीर|प्रोजेक्ट|प्रकल्प|कौशल्य|who is|about you|who are you|your creator|skills|tech|stack|contact|email|portfolio|india|streak|contributions|repos|projects|work)/.test(q)) {
      if (/(contact|email|hire|reach)/.test(q)) {
        return {
          mood: "happy",
          label: "✉️ Contact Info",
          html: `You can reach <b>${o.name}</b> at <a href="mailto:${o.email}">${o.email}</a>, visit his <a href="${o.portfolioUrl}" target="_blank">Portfolio</a>, or explore <a href="${o.githubUrl}" target="_blank">GitHub</a>.`,
          plain: `You can email ${o.name} at ${o.email} or visit his portfolio and GitHub.`,
        };
      }
      if (/(skill|stack|tech|language|code)/.test(q)) {
        const topLangs = st.topLanguages.slice(0, 6).map((l) => `${l.name} (${l.count})`).join(", ");
        return {
          mood: "talk",
          label: "⚡ Tech Stack",
          html: `${o.name} works with <b>${o.skills.slice(0, 10).join(", ")}</b>. Top repo languages: ${topLangs}.`,
          plain: `${o.name} builds with ${o.skills.slice(0, 8).join(", ")}.`,
        };
      }
      if (/(streak|contribution|stats|how many repo)/.test(q)) {
        return {
          mood: "happy",
          label: "📊 Live GitHub Stats",
          html: `${o.name} has <b>${st.totalRepos} public repos</b> and <b>${st.totalContributions} contributions</b> across ${st.activeDays} active days (longest streak: ${st.longestStreak} days, peak day: ${st.peakDay.contributionCount} commits on ${st.peakDay.date}).`,
          plain: `${o.name} has ${st.totalRepos} public repositories and ${st.totalContributions} contributions, with a longest streak of ${st.longestStreak} days.`,
        };
      }
      return {
        mood: "happy",
        label: "✨ About Ranveer",
        html: `${o.bio} He has <b>${st.totalRepos} public repos</b> and <b>${st.totalContributions} contributions</b>. Check out his <a href="${o.portfolioUrl}" target="_blank">Portfolio</a>!`,
        plain: `${o.bio} He has ${st.totalRepos} public repos and ${st.totalContributions} contributions.`,
      };
    }

    return null;
  }

  async function handleQuery(rawText) {
    const q = rawText.trim();
    if (!q || !model) return;
    addMessage("user", q.replace(/</g, "&lt;"));
    setMood("think", "🤔 Thinking...");

    const lang = currentLangObj();
    let qEn = q;
    if (lang.code !== "en" || /[^\x00-\x7F]/.test(q)) {
      qEn = await translateText(q, "en", "auto");
    }

    const small = detectSmallTalk(qEn);
    if (small) {
      if (small.kind === "greeting") {
        setMood("wave", small.label);
        addMessage("bot", lang.greeting);
        speakText(lang.greeting);
        return;
      }
      const replyTranslated = lang.code === "en" ? small.reply : await translateText(small.reply, lang.code, "en");
      setMood(small.mood, small.label);
      addMessage("bot", replyTranslated);
      speakText(replyTranslated);
      return;
    }

    const matched = answerRanveerQuery(qEn);
    if (matched) {
      let outHtml = matched.html;
      let outPlain = matched.plain;
      if (lang.code !== "en") {
        outPlain = await translateText(matched.plain, lang.code, "en");
        outHtml = outPlain;
      }
      setMood(matched.mood, matched.label);
      addMessage("bot", outHtml);
      speakText(outPlain);
      return;
    }

    // Strict Ranveer-only scope guard (refuses unrelated world trivia)
    setMood("refuse", "🙅 Only Ranveer Info!");
    addMessage("bot", lang.refusal);
    speakText(lang.refusal);
  }

  function openPreviewPopup(repo) {
    els.modalTitle.textContent = repo.name;
    els.modalMeta.textContent = `${repo.language} · ${repo.createdAt}`;
    els.modalDesc.textContent = repo.highlights || repo.description;
    els.modalGithubLink.href = repo.url;
    els.modalGithubLink.textContent = `${repo.name} ↗`;

    const interactiveSrc = repo.dashboardUrl || repo.homepage || "";
    if (interactiveSrc) {
      els.modalLiveLink.href = interactiveSrc;
      els.modalLiveLink.classList.remove("hidden");
      els.modalBody.innerHTML = `<iframe src="${interactiveSrc}" title="${repo.name} Interactive Preview" loading="lazy"></iframe>`;
    } else {
      els.modalLiveLink.classList.add("hidden");
      const shot = repo.previewImage ? `<img src="${repo.previewImage}" alt="${repo.name} preview" class="preview-shot" />` : "";
      els.modalBody.innerHTML = `${shot}<pre id="modalReadme">Loading repository README from GitHub...</pre>`;
      fetch(`https://raw.githubusercontent.com/ranveeramilkanthwar-cyber/${repo.name}/main/README.md`)
        .then((r) => (r.ok ? r.text() : fetch(`https://raw.githubusercontent.com/ranveeramilkanthwar-cyber/${repo.name}/master/README.md`).then((r2) => (r2.ok ? r2.text() : ""))))
        .then((txt) => {
          const pre = document.getElementById("modalReadme");
          if (pre) pre.textContent = txt ? txt.slice(0, 2800) : `${repo.highlights}\n\nRepository: ${repo.url}`;
        })
        .catch(() => {});
    }
    els.modal.classList.remove("hidden");
  }

  function renderReposList() {
    els.repoList.innerHTML = "";
    model.repos.slice(0, 16).forEach((repo) => {
      const card = document.createElement("div");
      card.className = "repo-mini-card";
      const thumb = repo.previewImage
        ? `<img src="${repo.previewImage}" alt="${repo.name}" class="repo-mini-thumb" loading="lazy" />`
        : "";
      const hasInteractive = Boolean(repo.dashboardUrl || repo.homepage);
      card.innerHTML = `
        ${thumb}
        <div class="repo-mini-info">
          <h4><a href="${repo.url}" target="_blank" rel="noopener noreferrer" style="color:#0f172a;text-decoration:none">${repo.name} ↗</a></h4>
          <p>${repo.language} · ${repo.createdAt} · ${repo.highlights.slice(0, 74)}</p>
        </div>
        <div class="repo-actions">
          <button type="button" class="btn soft preview-btn">${hasInteractive ? "▶ Use App" : "🔍 Preview"}</button>
        </div>
      `;
      card.querySelector(".preview-btn").addEventListener("click", () => openPreviewPopup(repo));
      els.repoList.appendChild(card);
    });
  }

  els.chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = els.chatInput.value;
    els.chatInput.value = "";
    handleQuery(val);
  });

  els.voiceToggleBtn.addEventListener("click", () => {
    voiceOn = !voiceOn;
    els.voiceToggleBtn.textContent = voiceOn ? "🗣️ Talk: ON" : "🔇 Talk: OFF";
    if (!voiceOn && "speechSynthesis" in window) window.speechSynthesis.cancel();
  });

  els.langSelect.addEventListener("change", () => {
    const lang = currentLangObj();
    els.chatInput.placeholder = lang.placeholder || "Ask about Ranveer...";
    setMood("wave", `🌍 ${lang.name}`);
    addMessage("bot", lang.greeting);
    speakText(lang.greeting);
  });

  els.micBtn.addEventListener("click", () => {
    const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Rec) {
      addMessage("bot", "Voice mic input works in Chrome or Edge. Please type your question below!");
      return;
    }
    const rec = new Rec();
    rec.lang = currentLangObj().bcp47 || "en-IN";
    setMood("think", "🎙️ Listening...");
    rec.onresult = (ev) => {
      const spoken = ev.results?.[0]?.[0]?.transcript || "";
      if (spoken) handleQuery(spoken);
    };
    rec.onerror = () => setMood("idle", "✨ Ready");
    rec.start();
  });

  els.modalCloseBtn.addEventListener("click", () => {
    els.modal.classList.add("hidden");
    els.modalBody.innerHTML = "";
  });

  async function init() {
    const [res, liveRes] = await Promise.allSettled([
      fetch("knowledge_model.json"),
      fetch("https://ranveer-portfolio-mocha.vercel.app/api/github", { cache: "no-store" }),
    ]);
    if (res.status !== "fulfilled" || !res.value.ok) return;
    model = await res.value.json();
    if (liveRes.status === "fulfilled" && liveRes.value.ok) {
      try {
        const live = await liveRes.value.json();
        if (live?.repos?.length) {
          const prevMap = new Map(model.repos.map((r) => [r.name, r]));
          model.repos = live.repos.map((lr) => ({
            ...prevMap.get(lr.name),
            ...lr,
            highlights: prevMap.get(lr.name)?.highlights || lr.summary,
            keywords: prevMap.get(lr.name)?.keywords || [lr.language?.toLowerCase() || "code"],
            previewImage: lr.preview ? lr.preview.replace(/^\//, "") : (prevMap.get(lr.name)?.previewImage || ""),
          }));
          model.stats = { ...model.stats, ...live.stats };
        }
      } catch {}
    }
    for (const l of model.languages) {
      const opt = document.createElement("option");
      opt.value = l.code;
      opt.textContent = `${l.name} (${l.native})`;
      els.langSelect.appendChild(opt);
    }
    els.chatInput.placeholder = model.languages[0].placeholder;
    addMessage("bot", model.languages[0].greeting);
    renderReposList();

    // Auto-open small popup if URL has ?preview=<repo>
    const params = new URLSearchParams(window.location.search);
    const prevName = params.get("preview");
    if (prevName) {
      const found = model.repos.find((r) => r.name.toLowerCase() === prevName.toLowerCase());
      if (found) openPreviewPopup(found);
    }
  }

  init();
})();
