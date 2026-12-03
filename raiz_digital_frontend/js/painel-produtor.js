if (exigirAutenticacao()) {
  const produtor = obterProdutor();
  document.getElementById("saudacaoProdutor").textContent = `Olá, ${produtor?.nome || "produtor"}!`;
  carregarMeusProdutos();
}

document.getElementById("btnLogout").addEventListener("click", () => encerrarSessao());

function escapar(valor) {
  const div = document.createElement("div");
  div.textContent = valor ?? "";
  return div.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}

function informacoesValidade(expiraEm) {
  const expira = new Date(expiraEm);
  const horas = Math.max(0, Math.ceil((expira - new Date()) / 3600000));
  const dias = Math.ceil(horas / 24);
  const texto = horas <= 24 ? `Expira em ${horas}h` : `Expira em ${dias} dias`;
  return { texto, urgente: horas <= 48 };
}

async function carregarMeusProdutos() {
  const lista = document.getElementById("meusProdutos");
  try {
    const resposta = await fetchAutenticado("/meus-produtos");
    const produtos = await resposta.json();
    if (!resposta.ok) throw new Error(produtos.erro || "Erro ao carregar produtos");
    if (!produtos.length) {
      lista.innerHTML = '<div class="alert alert-light border">Você ainda não cadastrou produtos.</div>';
      return;
    }
    lista.innerHTML = produtos.map((produto) => {
      const validade = informacoesValidade(produto.expira_em);
      return `
      <article class="dashboard-product">
        <a class="dashboard-product-main" href="detalhes.html?id=${produto.id}" aria-label="Ver detalhes de ${escapar(produto.nome_produto)}">
          <img src="${escapar(produto.imagem_url || "img/logo.png")}" alt="${escapar(produto.nome_produto)}">
          <div class="flex-grow-1">
            <h3>${escapar(produto.nome_produto)}</h3>
            <p class="mb-1">${escapar(produto.categoria)} · R$ ${Number(produto.preco).toFixed(2).replace(".", ",")} / ${escapar(produto.unidade || "unidade")}</p>
            <small class="text-muted">${escapar(produto.quantidade || "Quantidade não informada")}</small>
            <div class="expiry-status ${validade.urgente ? "expiry-urgent" : ""}"><i class="bi bi-clock"></i> ${validade.texto}</div>
          </div>
        </a>
        <div class="d-flex gap-2 flex-wrap">
          <button class="btn btn-success btn-sm" type="button" onclick="confirmarDisponibilidade(${produto.id}, this)"><i class="bi bi-check2-circle"></i> Confirmar disponibilidade</button>
          <a class="btn btn-outline-success btn-sm" href="cadastro-produto.html?id=${produto.id}"><i class="bi bi-pencil"></i> Editar</a>
          <button class="btn btn-outline-danger btn-sm" type="button" onclick="excluirProduto(${produto.id})"><i class="bi bi-trash"></i> Excluir</button>
        </div>
      </article>`;
    }).join("");
  } catch (erro) {
    if (erro.message !== "Sessão expirada") lista.innerHTML = `<div class="alert alert-danger">${escapar(erro.message)}</div>`;
  }
}

async function confirmarDisponibilidade(id, botao) {
  const confirmado = window.confirm(
    "Tem certeza de que este produto ainda está disponível? Ao confirmar, o anúncio ficará ativo por mais 7 dias."
  );
  if (!confirmado) return;

  botao.disabled = true;
  try {
    const resposta = await fetchAutenticado(`/produtos/${id}/confirmar-disponibilidade`, { method: "POST" });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro ao confirmar disponibilidade");
    await carregarMeusProdutos();
  } catch (erro) {
    if (erro.message !== "Sessão expirada") window.alert(erro.message);
    botao.disabled = false;
  }
}

async function excluirProduto(id) {
  const confirmado = window.confirm(
    "Tem certeza de que deseja excluir este produto? Essa ação não poderá ser desfeita."
  );
  if (!confirmado) return;
  try {
    const resposta = await fetchAutenticado(`/produtos/${id}`, { method: "DELETE" });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro ao excluir produto");
    if (dados.aviso) window.alert(dados.aviso);
    carregarMeusProdutos();
  } catch (erro) {
    if (erro.message !== "Sessão expirada") window.alert(erro.message);
  }
}
