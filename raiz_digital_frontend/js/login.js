const formLogin = document.getElementById("formLogin");
const alertaLogin = document.getElementById("alertaLogin");

if (obterToken()) {
  window.location.replace(obterProdutor()?.is_admin ? "admin.html" : "painel-produtor.html");
}

function mostrarAlerta(mensagem, tipo = "danger") {
  alertaLogin.className = `alert alert-${tipo} mt-3`;
  alertaLogin.textContent = mensagem;
}

formLogin.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const botao = formLogin.querySelector("button[type='submit']");
  botao.disabled = true;
  alertaLogin.classList.add("d-none");
  try {
    const resposta = await fetch(`${API_URL}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: document.getElementById("email").value.trim(),
        senha: document.getElementById("senha").value
      })
    });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Não foi possível entrar");
    salvarSessao(dados.token, dados.produtor);
    window.location.href = dados.produtor.is_admin ? "admin.html" : "painel-produtor.html";
  } catch (erro) {
    mostrarAlerta(erro.message === "Failed to fetch" ? "Backend indisponível." : erro.message);
  } finally {
    botao.disabled = false;
  }
});
