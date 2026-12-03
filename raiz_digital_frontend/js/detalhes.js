/*
  DETALHES.JS
  Responsável por carregar dinamicamente os dados de um produto específico.

  Fluxo:
  1. Lê o ID do produto na URL.
     Exemplo: detalhes.html?id=3

  2. Envia uma requisição para o backend:
     GET http://127.0.0.1:5000/produtos/3

  3. Preenche a página com os dados retornados pelo banco.
*/

const params = new URLSearchParams(window.location.search);
const produtoId = params.get("id");

const conteudoProduto = document.getElementById("conteudoProduto");
const mensagemErro = document.getElementById("mensagemErro");

async function carregarDetalhesProduto() {
  if (!produtoId) {
    mostrarErro("Produto não informado na URL.");
    return;
  }

  try {
    const resposta = await fetch(`http://127.0.0.1:5000/produtos/${produtoId}`);

    if (!resposta.ok) {
      mostrarErro("Produto não encontrado.");
      return;
    }

    const produto = await resposta.json();

    preencherTela(produto);

  } catch (erro) {
    console.error("Erro ao buscar produto:", erro);
    mostrarErro("Erro ao conectar com o backend.");
  }
}

function preencherTela(produto) {
  const imagemPadrao =
    "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=900&q=80";

  const imagens = produto.imagens_url?.length
    ? produto.imagens_url
    : [produto.imagem_url || imagemPadrao];
  const imagem = imagens[0];

  document.getElementById("breadcrumbProduto").innerText = produto.nome_produto;
  document.getElementById("imagemProduto").src = imagem;
  document.getElementById("imagemProduto").alt = produto.nome_produto;
  const miniaturas = document.getElementById("miniaturasProduto");
  miniaturas.innerHTML = imagens.map((url, indice) => `
    <button type="button" class="product-thumbnail ${indice === 0 ? "active" : ""}" data-image-index="${indice}">
      <img src="${url}" alt="Foto ${indice + 1} de ${produto.nome_produto}">
    </button>`).join("");
  miniaturas.querySelectorAll("[data-image-index]").forEach((botao) => {
    botao.addEventListener("click", () => {
      document.getElementById("imagemProduto").src = imagens[Number(botao.dataset.imageIndex)];
      miniaturas.querySelectorAll(".product-thumbnail").forEach((item) => item.classList.remove("active"));
      botao.classList.add("active");
    });
  });

  document.getElementById("nomeProduto").innerText = produto.nome_produto;
  document.getElementById("nomeProdutor").innerText = produto.nome_produtor;
  document.getElementById("cidadeProduto").innerText = produto.cidade;

  document.getElementById("precoProduto").innerText =
    `R$ ${Number(produto.preco).toFixed(2).replace(".", ",")} / ${produto.unidade || "unidade"}`;

  document.getElementById("descricaoProduto").innerText =
    produto.descricao || "Produto cadastrado na plataforma Raiz Digital.";

  document.getElementById("categoriaProduto").innerText =
    produto.categoria || "Não informada";

  document.getElementById("quantidadeProduto").innerText =
    `${produto.quantidade || "Não informada"} ${produto.unidade || ""}`;

  document.getElementById("nomeProdutorCard").innerText = produto.nome_produtor;
  document.getElementById("cidadeProdutorCard").innerText = produto.cidade;

  const mensagemWhatsapp = encodeURIComponent(
    `Olá, tenho interesse no produto ${produto.nome_produto} anunciado no Raiz Digital.`
  );

  document.getElementById("botaoWhatsapp").href =
    `https://wa.me/55${produto.whatsapp}?text=${mensagemWhatsapp}`;
}

function mostrarErro(mensagem) {
  mensagemErro.innerText = mensagem;
  mensagemErro.classList.remove("d-none");
  conteudoProduto.classList.add("d-none");
}

carregarDetalhesProduto();
