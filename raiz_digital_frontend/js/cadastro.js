/*
  CADASTRO.JS
  Envia os dados do formulário e a imagem para o backend Flask.
*/

const formProduto = document.getElementById("formProduto");
const alertaCadastro = document.getElementById("alertaCadastro");
const produtoId = new URLSearchParams(window.location.search).get("id");
const inputFotos = document.getElementById("fotoProduto");
const previewFotos = document.getElementById("previewFotos");
let imagensExistentes = [];
let imagensRemovidas = [];

if (exigirAutenticacao() && produtoId) carregarProdutoParaEdicao();

async function carregarProdutoParaEdicao() {
  try {
    const resposta = await fetch(`${API_URL}/produtos/${produtoId}`);
    const produto = await resposta.json();
    if (!resposta.ok) throw new Error(produto.erro || produto.mensagem || "Produto não encontrado");
    document.getElementById("nomeProduto").value = produto.nome_produto || "";
    document.getElementById("categoriaProduto").value = produto.categoria || "";
    document.getElementById("precoProduto").value = Number(produto.preco).toFixed(2).replace(".", ",");
    document.getElementById("quantidadeProduto").value = produto.quantidade || "";
    document.getElementById("unidadeProduto").value = produto.unidade || "";
    document.getElementById("descricaoProduto").value = produto.descricao || "";
    imagensExistentes = produto.imagens_url || (produto.imagem_url ? [produto.imagem_url] : []);
    renderizarPreview();
    document.getElementById("tituloPagina").textContent = "Editar produto";
    document.getElementById("btnSalvarProduto").textContent = "Salvar alterações";
  } catch (erro) {
    exibirAlerta(erro.message, "danger");
  }
}

function renderizarPreview() {
  previewFotos.innerHTML = imagensExistentes.map((url) => `
    <div class="image-preview-item">
      <img src="${url}" alt="Foto atual do produto">
      <button type="button" class="btn-remove-image" data-url="${url}" aria-label="Remover foto"><i class="bi bi-x-lg"></i></button>
    </div>`).join("");

  previewFotos.querySelectorAll("[data-url]").forEach((botao) => {
    botao.addEventListener("click", () => {
      imagensRemovidas.push(botao.dataset.url);
      imagensExistentes = imagensExistentes.filter((url) => url !== botao.dataset.url);
      renderizarPreview();
    });
  });
}

inputFotos.addEventListener("change", () => {
  if (imagensExistentes.length + inputFotos.files.length > 3) {
    exibirAlerta("O produto pode ter no máximo 3 fotos.", "warning");
    inputFotos.value = "";
  }
});

function exibirAlerta(mensagem, tipo) {
  alertaCadastro.className = `alert alert-${tipo} mt-3`;
  alertaCadastro.textContent = mensagem;
}

formProduto.addEventListener("submit", async (evento) => {
  evento.preventDefault();

  const formData = new FormData();

  formData.append("nome_produto", document.getElementById("nomeProduto").value);
  formData.append("categoria", document.getElementById("categoriaProduto").value);

  const precoTratado = document
    .getElementById("precoProduto")
    .value
    .replace("R$", "")
    .replace(",", ".")
    .trim();

  formData.append("preco", precoTratado);
  formData.append("quantidade", document.getElementById("quantidadeProduto").value);
  formData.append("unidade", document.getElementById("unidadeProduto").value);
  formData.append("descricao", document.getElementById("descricaoProduto").value);

  const arquivosImagem = Array.from(inputFotos.files);
  if (imagensExistentes.length + arquivosImagem.length > 3) {
    exibirAlerta("O produto pode ter no máximo 3 fotos.", "warning");
    return;
  }
  arquivosImagem.forEach((arquivo) => formData.append("imagens", arquivo));
  formData.append("imagens_removidas", JSON.stringify(imagensRemovidas));

  const botao = document.getElementById("btnSalvarProduto");
  botao.disabled = true;
  try {
    const resposta = await fetchAutenticado(`/produtos${produtoId ? `/${produtoId}` : ""}`, {
      method: produtoId ? "PUT" : "POST",
      body: formData
    });

    const resultado = await resposta.json();

    if (resposta.ok) {
      exibirAlerta(produtoId ? "Produto atualizado com sucesso!" : "Produto cadastrado com sucesso!", "success");
      setTimeout(() => { window.location.href = "painel-produtor.html"; }, 800);
    } else {
      exibirAlerta(resultado.erro || "Erro ao salvar produto.", "danger");
    }

  } catch (erro) {
    if (erro.message !== "Sessão expirada") exibirAlerta("Erro ao conectar com o backend.", "danger");
    console.error("Erro:", erro);
  } finally {
    botao.disabled = false;
  }
});
