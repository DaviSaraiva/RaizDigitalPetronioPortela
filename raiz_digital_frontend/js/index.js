/*
  INDEX.JS
  Carrega produtos do backend com paginação e busca no banco de dados.
*/

const campoBuscaHero = document.getElementById("campoBuscaHero");
const btnBuscaHero = document.getElementById("btnBuscaHero");
const campoBuscaProdutos = document.getElementById("campoBuscaProdutos");
const listaProdutos = document.getElementById("listaProdutos");
const mensagemSemResultado = document.getElementById("mensagemSemResultado");
const paginacao = document.getElementById("paginacao");

let paginaAtual = 1;
const limitePorPagina = 10;
let termoBuscaAtual = "";

async function carregarProdutos(pagina = 1, busca = "") {
  try {
    const url = `http://127.0.0.1:5000/produtos?page=${pagina}&limit=${limitePorPagina}&busca=${encodeURIComponent(busca)}`;

    const resposta = await fetch(url);
    const dados = await resposta.json();

    montarCards(dados.produtos);
    montarPaginacao(dados.pagina_atual, dados.total_paginas);

    paginaAtual = dados.pagina_atual;
    termoBuscaAtual = dados.busca || "";

  } catch (erro) {
    console.error("Erro ao carregar produtos:", erro);

    listaProdutos.innerHTML = `
      <div class="col-12">
        <div class="alert alert-danger">
          Erro ao carregar produtos do backend.
        </div>
      </div>
    `;
  }
}

function montarCards(produtos) {
  listaProdutos.innerHTML = "";

  if (!produtos || produtos.length === 0) {
    mensagemSemResultado.classList.remove("d-none");
    return;
  }

  mensagemSemResultado.classList.add("d-none");

  produtos.forEach((produto) => {
    const imagem = produto.imagem_url ||
      "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=700&q=80";

    const card = `
      <div class="col-md-6 col-lg-3 product-item">
        <article class="product-card">
          <a href="detalhes.html?id=${produto.id}" class="text-decoration-none text-dark">
            <img src="${imagem}" alt="${produto.nome_produto}">
            <div class="product-card-body">
              <h3>${produto.nome_produto}</h3>
              <p><i class="bi bi-geo-alt"></i> ${produto.cidade} - PI</p>
              <strong>
                R$ ${Number(produto.preco).toFixed(2).replace(".", ",")} / ${produto.unidade || "unidade"}
              </strong>
            </div>
          </a>

          <div class="px-3 pb-3">
            <a
              class="btn btn-success btn-sm w-100"
              href="https://wa.me/55${produto.whatsapp}?text=Olá,%20tenho%20interesse%20no%20produto%20${encodeURIComponent(produto.nome_produto)}%20anunciado%20no%20Raiz%20Digital."
              target="_blank"
            >
              <i class="bi bi-whatsapp me-1"></i> Ver no WhatsApp
            </a>
          </div>
        </article>
      </div>
    `;

    listaProdutos.innerHTML += card;
  });
}

function montarPaginacao(paginaAtual, totalPaginas) {
  paginacao.innerHTML = "";

  if (totalPaginas <= 1) {
    return;
  }

  paginacao.innerHTML += `
    <li class="page-item ${paginaAtual === 1 ? "disabled" : ""}">
      <button class="page-link" onclick="mudarPagina(${paginaAtual - 1})">
        Anterior
      </button>
    </li>
  `;

  for (let pagina = 1; pagina <= totalPaginas; pagina++) {
    paginacao.innerHTML += `
      <li class="page-item ${pagina === paginaAtual ? "active" : ""}">
        <button class="page-link" onclick="mudarPagina(${pagina})">
          ${pagina}
        </button>
      </li>
    `;
  }

  paginacao.innerHTML += `
    <li class="page-item ${paginaAtual === totalPaginas ? "disabled" : ""}">
      <button class="page-link" onclick="mudarPagina(${paginaAtual + 1})">
        Próxima
      </button>
    </li>
  `;
}

function mudarPagina(pagina) {
  carregarProdutos(pagina, termoBuscaAtual);

  document.getElementById("produtos").scrollIntoView({
    behavior: "smooth"
  });
}

function executarBusca() {
  const termo = campoBuscaHero.value || campoBuscaProdutos.value;

  campoBuscaHero.value = termo;
  campoBuscaProdutos.value = termo;

  carregarProdutos(1, termo);

  document.getElementById("produtos").scrollIntoView({
    behavior: "smooth"
  });
}

btnBuscaHero.addEventListener("click", executarBusca);

campoBuscaHero.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") {
    evento.preventDefault();
    executarBusca();
  }
});

campoBuscaProdutos.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") {
    evento.preventDefault();
    executarBusca();
  }
});

// Busca automática enquanto digita na busca da vitrine
campoBuscaProdutos.addEventListener("input", () => {
  carregarProdutos(1, campoBuscaProdutos.value);
});

// Filtro por categoria também vai ao backend
document.querySelectorAll(".category-card").forEach((botao) => {
  botao.addEventListener("click", () => {
    const categoria = botao.dataset.categoria;

    campoBuscaProdutos.value = categoria;
    campoBuscaHero.value = categoria;

    carregarProdutos(1, categoria);

    document.getElementById("produtos").scrollIntoView({
      behavior: "smooth"
    });
  });
});

// Carrega a primeira página ao abrir o site
carregarProdutos(1);