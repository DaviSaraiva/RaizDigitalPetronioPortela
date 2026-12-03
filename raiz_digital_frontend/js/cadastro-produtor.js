const formProdutor = document.getElementById("formProdutor");
const alertaProdutor = document.getElementById("alertaProdutor");
criarAutocompleteCidade("cidade", "cidadeIbgeId");

function alerta(mensagem, tipo = "danger") {
  alertaProdutor.className = `alert alert-${tipo} mt-3`;
  alertaProdutor.textContent = mensagem;
}

formProdutor.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const senha = document.getElementById("senha").value;
  if (!document.getElementById("cidadeIbgeId").value) {
    alerta("Selecione uma cidade válida na lista de sugestões.");
    document.getElementById("cidade").focus();
    return;
  }
  if (senha !== document.getElementById("confirmarSenha").value) {
    alerta("As senhas não coincidem.");
    return;
  }
  const botao = formProdutor.querySelector("button[type='submit']");
  botao.disabled = true;
  try {
    const resposta = await fetch(`${API_URL}/produtores`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        nome: document.getElementById("nome").value.trim(),
        email: document.getElementById("email").value.trim(),
        whatsapp: document.getElementById("whatsapp").value,
        cidade: document.getElementById("cidade").value.trim(),
        cidade_ibge_id: Number(document.getElementById("cidadeIbgeId").value),
        senha
      })
    });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Não foi possível criar a conta");
    alerta("Conta criada! Redirecionando para o login...", "success");
    setTimeout(() => { window.location.href = "login.html"; }, 1000);
  } catch (erro) {
    alerta(erro.message === "Failed to fetch" ? "Backend indisponível." : erro.message);
  } finally {
    botao.disabled = false;
  }
});
