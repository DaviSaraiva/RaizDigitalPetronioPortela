const API_URL = "http://127.0.0.1:5000";
const TEMPO_MAXIMO_INATIVIDADE = 30 * 60 * 1000;
const CHAVE_ULTIMA_ATIVIDADE = "ultima_atividade";
let ultimaGravacaoAtividade = 0;

function obterToken() {
  return localStorage.getItem("token");
}

function obterProdutor() {
  try {
    return JSON.parse(localStorage.getItem("produtor")) || null;
  } catch {
    return null;
  }
}

function salvarSessao(token, produtor) {
  localStorage.setItem("token", token);
  localStorage.setItem("produtor", JSON.stringify(produtor));
  localStorage.setItem(CHAVE_ULTIMA_ATIVIDADE, String(Date.now()));
}

function encerrarSessao(redirecionar = true) {
  localStorage.removeItem("token");
  localStorage.removeItem("produtor");
  localStorage.removeItem(CHAVE_ULTIMA_ATIVIDADE);
  if (redirecionar) window.location.href = "login.html";
}

function sessaoEstaInativa() {
  if (!obterToken()) return false;
  const ultimaAtividade = Number(localStorage.getItem(CHAVE_ULTIMA_ATIVIDADE));
  if (!ultimaAtividade) {
    localStorage.setItem(CHAVE_ULTIMA_ATIVIDADE, String(Date.now()));
    return false;
  }
  return Date.now() - ultimaAtividade >= TEMPO_MAXIMO_INATIVIDADE;
}

function validarInatividade() {
  if (sessaoEstaInativa()) {
    encerrarSessao();
    return false;
  }
  return true;
}

function registrarAtividade() {
  if (!obterToken() || !validarInatividade()) return;
  const agora = Date.now();
  if (agora - ultimaGravacaoAtividade >= 30000) {
    localStorage.setItem(CHAVE_ULTIMA_ATIVIDADE, String(agora));
    ultimaGravacaoAtividade = agora;
  }
}

function exigirAutenticacao() {
  if (!obterToken() || !validarInatividade()) {
    window.location.replace("login.html");
    return false;
  }
  return true;
}

async function fetchAutenticado(caminho, opcoes = {}) {
  if (!validarInatividade()) throw new Error("Sessão encerrada por inatividade");
  registrarAtividade();
  const headers = new Headers(opcoes.headers || {});
  headers.set("Authorization", `Bearer ${obterToken()}`);
  const resposta = await fetch(`${API_URL}${caminho}`, { ...opcoes, headers });
  if (resposta.status === 401) {
    encerrarSessao();
    throw new Error("Sessão expirada");
  }
  return resposta;
}

if (obterToken()) {
  validarInatividade();
  ["pointerdown", "keydown", "scroll", "touchstart"].forEach((evento) => {
    window.addEventListener(evento, registrarAtividade, { passive: true });
  });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) validarInatividade();
  });
  window.setInterval(validarInatividade, 60000);
}
