if (!exigirAutenticacao()) throw new Error("Autenticação necessária");

const autocompletePerfil = criarAutocompleteCidade("perfilCidade", "perfilCidadeIbgeId");
const formPerfil = document.getElementById("formPerfil");
const alertaPerfil = document.getElementById("alertaPerfil");
const produtorSessao = obterProdutor();

if (produtorSessao?.is_admin) {
  const linkPainel = document.getElementById("linkPainel");
  linkPainel.href = "admin.html";
  linkPainel.innerHTML = '<i class="bi bi-shield-lock"></i> Administração';
}

document.getElementById("btnLogout").addEventListener("click", () => encerrarSessao());

function mostrarAlerta(mensagem, tipo = "danger") {
  alertaPerfil.className = `alert alert-${tipo} mt-3`;
  alertaPerfil.textContent = mensagem;
}

async function carregarPerfil() {
  try {
    const resposta = await fetchAutenticado("/me");
    const perfil = await resposta.json();
    if (!resposta.ok) throw new Error(perfil.erro || "Erro ao carregar perfil");
    document.getElementById("perfilNome").value = perfil.nome;
    document.getElementById("perfilEmail").value = perfil.email;
    document.getElementById("perfilWhatsapp").value = perfil.whatsapp;
    await autocompletePerfil.definir(perfil.cidade_ibge_id, perfil.cidade);
  } catch (erro) {
    if (erro.message !== "Sessão expirada") mostrarAlerta(erro.message);
  }
}

formPerfil.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const novaSenha = document.getElementById("novaSenha").value;
  if (novaSenha !== document.getElementById("confirmarNovaSenha").value) {
    mostrarAlerta("A confirmação da nova senha não corresponde.");
    return;
  }
  const cidadeId = document.getElementById("perfilCidadeIbgeId").value;
  if (!cidadeId) {
    mostrarAlerta("Selecione uma cidade válida na lista de sugestões.");
    return;
  }
  const botao = document.getElementById("btnSalvarPerfil");
  botao.disabled = true;
  try {
    const resposta = await fetchAutenticado("/me", {
      method: "PUT", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        nome: document.getElementById("perfilNome").value.trim(),
        email: document.getElementById("perfilEmail").value.trim(),
        whatsapp: document.getElementById("perfilWhatsapp").value,
        cidade: document.getElementById("perfilCidade").value,
        cidade_ibge_id: Number(cidadeId),
        senha_atual: document.getElementById("senhaAtual").value,
        nova_senha: novaSenha
      })
    });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro ao atualizar perfil");
    localStorage.setItem("produtor", JSON.stringify(dados.produtor));
    document.getElementById("senhaAtual").value = "";
    document.getElementById("novaSenha").value = "";
    document.getElementById("confirmarNovaSenha").value = "";
    mostrarAlerta("Perfil atualizado com sucesso!", "success");
  } catch (erro) {
    if (erro.message !== "Sessão expirada") mostrarAlerta(erro.message);
  } finally { botao.disabled = false; }
});

carregarPerfil();
