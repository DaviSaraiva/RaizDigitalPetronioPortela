function normalizarCidade(texto) {
  return (texto || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}

function criarAutocompleteCidade(inputId, hiddenId) {
  const input = document.getElementById(inputId);
  const hidden = document.getElementById(hiddenId);
  const lista = document.createElement("div");
  lista.className = "city-suggestions d-none";
  input.parentElement.classList.add("city-autocomplete");
  input.insertAdjacentElement("afterend", lista);
  let municipios = [];
  let erroCarregamento = false;

  const ready = fetch(`${API_URL}/municipios-piaui`)
    .then((resposta) => {
      if (!resposta.ok) throw new Error("Lista de cidades indisponível");
      return resposta.json();
    })
    .then((dados) => { municipios = dados; })
    .catch((erro) => {
      erroCarregamento = true;
      input.setCustomValidity("Não foi possível carregar as cidades. Verifique se o backend está ligado.");
      console.error("Erro ao carregar municípios:", erro);
    });

  function selecionar(municipio) {
    input.value = municipio.nome;
    hidden.value = municipio.id;
    input.setCustomValidity("");
    lista.classList.add("d-none");
  }

  function pesquisar() {
    hidden.value = "";
    const termo = normalizarCidade(input.value);
    input.setCustomValidity(termo ? "Selecione uma cidade na lista de sugestões." : "");
    if (!termo) { lista.classList.add("d-none"); return; }
    if (erroCarregamento) {
      lista.innerHTML = '<p class="city-no-results text-danger">Não foi possível carregar as cidades. Verifique se o backend está ligado.</p>';
      lista.classList.remove("d-none");
      return;
    }
    const resultados = municipios.filter((item) => normalizarCidade(item.nome).includes(termo)).slice(0, 8);
    lista.innerHTML = resultados.length
      ? resultados.map((item) => `<button type="button" data-cidade-id="${item.id}">${item.nome}<small>PI</small></button>`).join("")
      : '<p class="city-no-results">Nenhuma cidade encontrada. Verifique a digitação.</p>';
    lista.classList.remove("d-none");
    lista.querySelectorAll("[data-cidade-id]").forEach((botao) => {
      botao.addEventListener("mousedown", (evento) => {
        evento.preventDefault();
        selecionar(municipios.find((item) => item.id === Number(botao.dataset.cidadeId)));
      });
    });
  }

  input.addEventListener("input", pesquisar);
  input.addEventListener("focus", () => { if (input.value && !hidden.value) pesquisar(); });
  input.addEventListener("blur", () => window.setTimeout(() => lista.classList.add("d-none"), 150));

  return {
    ready,
    definir: async (id, nome = "") => {
      await ready;
      const municipio = municipios.find((item) => item.id === Number(id))
        || municipios.find((item) => normalizarCidade(item.nome) === normalizarCidade(nome));
      if (municipio) selecionar(municipio);
      else { input.value = nome; hidden.value = ""; input.setCustomValidity(nome ? "Selecione uma cidade válida." : ""); }
    }
  };
}
