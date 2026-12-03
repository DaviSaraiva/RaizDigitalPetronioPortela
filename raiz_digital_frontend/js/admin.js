const sessaoAdmin = obterProdutor();
if (!obterToken() || !sessaoAdmin?.is_admin) window.location.replace("login.html");

const modalUsuario = new bootstrap.Modal(document.getElementById("modalUsuario"));
const modalProduto = new bootstrap.Modal(document.getElementById("modalProdutoAdmin"));
const modalProdutosProdutor = new bootstrap.Modal(document.getElementById("modalProdutosProdutor"));
const usuarioId = document.getElementById("usuarioId");
const usuarioNome = document.getElementById("usuarioNome");
const usuarioEmail = document.getElementById("usuarioEmail");
const usuarioWhatsapp = document.getElementById("usuarioWhatsapp");
const usuarioCidade = document.getElementById("usuarioCidade");
const usuarioCidadeIbgeId = document.getElementById("usuarioCidadeIbgeId");
const usuarioSenha = document.getElementById("usuarioSenha");
const usuarioAdmin = document.getElementById("usuarioAdmin");
const produtoAdminId = document.getElementById("produtoAdminId");
const produtoAdminNome = document.getElementById("produtoAdminNome");
const produtoAdminProdutor = document.getElementById("produtoAdminProdutor");
const produtoAdminCategoria = document.getElementById("produtoAdminCategoria");
const produtoAdminPreco = document.getElementById("produtoAdminPreco");
const produtoAdminQuantidade = document.getElementById("produtoAdminQuantidade");
const produtoAdminUnidade = document.getElementById("produtoAdminUnidade");
const produtoAdminDescricao = document.getElementById("produtoAdminDescricao");
let usuarios = [];
let produtos = [];
let opcoesProdutores = [];
let produtosDoProdutor = [];
let produtorModalAtual = null;
let paginaUsuarios = 1;
let paginaProdutos = 1;
let totalPaginasUsuarios = 1;
let totalPaginasProdutos = 1;
let temporizadorBuscaUsuarios;
let temporizadorBuscaProdutos;
const autocompleteCidadeAdmin = criarAutocompleteCidade("usuarioCidade", "usuarioCidadeIbgeId");

document.getElementById("btnLogout").addEventListener("click", () => encerrarSessao());

function escapar(valor) {
  const div = document.createElement("div"); div.textContent = valor ?? "";
  return div.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}

function alertaAdmin(mensagem, tipo = "success") {
  const alerta = document.getElementById("alertaAdmin");
  alerta.className = `alert alert-${tipo}`; alerta.textContent = mensagem;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function carregarAdmin() {
  try {
    await Promise.all([carregarUsuarios(), carregarProdutosAdmin(), carregarOpcoesProdutores()]);
  } catch (erro) { if (erro.message !== "Sessão expirada") alertaAdmin(erro.message, "danger"); }
}

async function carregarUsuarios() {
  const busca = document.getElementById("buscaUsuarios").value;
  const resposta = await fetchAutenticado(`/admin/produtores?page=${paginaUsuarios}&limit=10&busca=${encodeURIComponent(busca)}`);
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || "Erro ao carregar usuários");
  usuarios = dados.itens;
  totalPaginasUsuarios = dados.total_paginas;
  document.getElementById("totalUsuarios").textContent = dados.total_registros;
  renderizarUsuarios();
  montarPaginacaoAdmin("paginacaoUsuarios", paginaUsuarios, totalPaginasUsuarios, "usuarios");
}

async function carregarProdutosAdmin() {
  const busca = document.getElementById("buscaProdutosAdmin").value;
  const resposta = await fetchAutenticado(`/admin/produtos?page=${paginaProdutos}&limit=10&busca=${encodeURIComponent(busca)}`);
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || "Erro ao carregar produtos");
  produtos = dados.itens;
  totalPaginasProdutos = dados.total_paginas;
  document.getElementById("totalProdutos").textContent = dados.total_registros;
  renderizarProdutos();
  montarPaginacaoAdmin("paginacaoProdutosAdmin", paginaProdutos, totalPaginasProdutos, "produtos");
}

async function carregarOpcoesProdutores() {
  const resposta = await fetchAutenticado("/admin/produtores-opcoes");
  opcoesProdutores = await resposta.json();
  if (!resposta.ok) throw new Error(opcoesProdutores.erro || "Erro ao carregar produtores");
  preencherProdutores();
}

function renderizarUsuarios() {
  document.getElementById("listaUsuarios").innerHTML = usuarios.length ? usuarios.map((u) => `<tr class="admin-producer-row" onclick="abrirProdutosDoProdutor(${u.id})"><td><button class="producer-name-link" type="button"><strong>${escapar(u.nome)}</strong><br><small>${escapar(u.email)}</small></button></td><td>${escapar(u.whatsapp)}</td><td>${escapar(u.cidade)}</td><td><span class="badge ${u.is_admin ? "text-bg-success" : "text-bg-secondary"}">${u.is_admin ? "Admin" : "Produtor"}</span></td><td><span class="badge rounded-pill text-bg-light">${u.total_produtos}</span></td><td class="text-nowrap" onclick="event.stopPropagation()"><button class="btn btn-outline-success btn-sm" onclick="abrirUsuario(${u.id})" title="Editar usuário"><i class="bi bi-pencil"></i></button> <button class="btn btn-outline-danger btn-sm" onclick="excluirUsuario(${u.id})" title="Excluir usuário" ${u.id === sessaoAdmin.id ? "disabled title='Conta em uso'" : ""}><i class="bi bi-trash"></i></button></td></tr>`).join("") : '<tr><td colspan="6" class="text-center py-4 text-muted">Nenhum usuário encontrado.</td></tr>';
}

function renderizarProdutos() {
  document.getElementById("listaProdutosAdmin").innerHTML = produtos.length ? produtos.map((p) => `<tr class="admin-product-row" onclick="window.location.href='detalhes.html?id=${p.id}'"><td><a href="detalhes.html?id=${p.id}" class="admin-product-link"><strong>${escapar(p.nome_produto)}</strong><br><small>${escapar(p.categoria)}</small></a></td><td>${escapar(p.nome_produtor)}<br><small>${escapar(p.cidade)}</small></td><td>R$ ${p.preco.toFixed(2).replace(".", ",")}</td><td>${new Date(p.expira_em).toLocaleDateString("pt-BR")}</td><td class="text-nowrap" onclick="event.stopPropagation()"><button class="btn btn-outline-success btn-sm" onclick="abrirProduto(${p.id})"><i class="bi bi-pencil"></i></button> <button class="btn btn-outline-danger btn-sm" onclick="excluirProdutoAdmin(${p.id})"><i class="bi bi-trash"></i></button></td></tr>`).join("") : '<tr><td colspan="5" class="text-center py-4 text-muted">Nenhum produto encontrado.</td></tr>';
}

function preencherProdutores() {
  document.getElementById("produtoAdminProdutor").innerHTML = opcoesProdutores.map((u) => `<option value="${u.id}">${escapar(u.nome)} (${escapar(u.email)})</option>`).join("");
}

async function abrirProdutosDoProdutor(id) {
  produtorModalAtual = id;
  const lista = document.getElementById("listaProdutosProdutor");
  lista.innerHTML = '<div class="text-center py-5"><div class="spinner-border text-success"></div><p class="mt-2">Carregando produtos...</p></div>';
  modalProdutosProdutor.show();
  try {
    const resposta = await fetchAutenticado(`/admin/produtores/${id}/produtos`);
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro ao carregar produtos do produtor");
    produtosDoProdutor = dados.produtos;
    document.getElementById("tituloProdutosProdutor").textContent = `Produtos de ${dados.produtor.nome} (${dados.total})`;
    document.getElementById("emailProdutosProdutor").textContent = dados.produtor.email;
    lista.innerHTML = produtosDoProdutor.length ? produtosDoProdutor.map((produto) => `
      <article class="producer-product-admin">
        <a href="detalhes.html?id=${produto.id}" class="producer-product-content">
          <img src="${escapar(produto.imagem_url || "img/logo.png")}" alt="${escapar(produto.nome_produto)}">
          <div><h3>${escapar(produto.nome_produto)}</h3><p class="mb-1">${escapar(produto.categoria)} · R$ ${produto.preco.toFixed(2).replace(".", ",")}</p><small class="text-muted">${escapar(produto.quantidade || "Quantidade não informada")} ${escapar(produto.unidade || "")}</small></div>
        </a>
        <div class="d-flex gap-2 flex-wrap">
          <a href="detalhes.html?id=${produto.id}" class="btn btn-outline-secondary btn-sm"><i class="bi bi-eye"></i> Visualizar</a>
          <button class="btn btn-outline-success btn-sm" onclick="editarProdutoDoProdutor(${produto.id})"><i class="bi bi-pencil"></i> Editar</button>
          <button class="btn btn-outline-danger btn-sm" onclick="excluirProdutoDoProdutor(${produto.id})"><i class="bi bi-trash"></i> Excluir</button>
        </div>
      </article>`).join("") : '<div class="alert alert-light border mb-0">Este produtor não possui produtos cadastrados.</div>';
  } catch (erro) {
    lista.innerHTML = `<div class="alert alert-danger mb-0">${escapar(erro.message)}</div>`;
  }
}

function editarProdutoDoProdutor(id) {
  modalProdutosProdutor.hide();
  window.setTimeout(() => abrirProduto(id), 180);
}

async function excluirProdutoDoProdutor(id) {
  if (!confirm("Excluir definitivamente este produto?")) return;
  try {
    const resposta = await fetchAutenticado(`/admin/produtos/${id}`, { method: "DELETE" });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "Erro ao excluir produto");
    if (dados.aviso) alertaAdmin(dados.aviso, "warning");
    await Promise.all([carregarUsuarios(), carregarProdutosAdmin()]);
    await abrirProdutosDoProdutor(produtorModalAtual);
  } catch (erro) { alertaAdmin(erro.message, "danger"); }
}

function montarPaginacaoAdmin(elementoId, atual, total, tipo) {
  const elemento = document.getElementById(elementoId);
  if (total <= 1) { elemento.innerHTML = ""; return; }
  const inicio = Math.max(1, atual - 2);
  const fim = Math.min(total, atual + 2);
  let html = `<li class="page-item ${atual === 1 ? "disabled" : ""}"><button class="page-link" onclick="mudarPaginaAdmin('${tipo}',${atual - 1})" aria-label="Página anterior"><i class="bi bi-chevron-left"></i></button></li>`;
  for (let pagina = inicio; pagina <= fim; pagina++) html += `<li class="page-item ${pagina === atual ? "active" : ""}"><button class="page-link" onclick="mudarPaginaAdmin('${tipo}',${pagina})">${pagina}</button></li>`;
  html += `<li class="page-item ${atual === total ? "disabled" : ""}"><button class="page-link" onclick="mudarPaginaAdmin('${tipo}',${atual + 1})" aria-label="Próxima página"><i class="bi bi-chevron-right"></i></button></li>`;
  elemento.innerHTML = html;
}

async function mudarPaginaAdmin(tipo, pagina) {
  if (tipo === "usuarios" && pagina >= 1 && pagina <= totalPaginasUsuarios) { paginaUsuarios = pagina; await carregarUsuarios(); }
  if (tipo === "produtos" && pagina >= 1 && pagina <= totalPaginasProdutos) { paginaProdutos = pagina; await carregarProdutosAdmin(); }
}

document.getElementById("buscaUsuarios").addEventListener("input", () => {
  clearTimeout(temporizadorBuscaUsuarios);
  temporizadorBuscaUsuarios = setTimeout(() => { paginaUsuarios = 1; carregarUsuarios(); }, 300);
});
document.getElementById("buscaProdutosAdmin").addEventListener("input", () => {
  clearTimeout(temporizadorBuscaProdutos);
  temporizadorBuscaProdutos = setTimeout(() => { paginaProdutos = 1; carregarProdutosAdmin(); }, 300);
});

function abrirUsuario(id = null) {
  const u = usuarios.find((item) => item.id === id);
  document.getElementById("formUsuario").reset(); document.getElementById("usuarioId").value = id || "";
  document.getElementById("tituloUsuario").textContent = u ? "Editar usuário" : "Novo usuário";
  if (u) { usuarioNome.value=u.nome; usuarioEmail.value=u.email; usuarioWhatsapp.value=u.whatsapp; autocompleteCidadeAdmin.definir(u.cidade_ibge_id, u.cidade); usuarioAdmin.checked=u.is_admin; }
  modalUsuario.show();
}

document.getElementById("formUsuario").addEventListener("submit", async (e) => {
  e.preventDefault(); const id=usuarioId.value;
  if (!usuarioCidadeIbgeId.value) { alertaAdmin("Selecione uma cidade válida na lista.", "danger"); usuarioCidade.focus(); return; }
  const dados={nome:usuarioNome.value,email:usuarioEmail.value,whatsapp:usuarioWhatsapp.value,cidade:usuarioCidade.value,cidade_ibge_id:Number(usuarioCidadeIbgeId.value),senha:usuarioSenha.value,is_admin:usuarioAdmin.checked};
  await salvarAdmin(`/admin/produtores${id ? `/${id}` : ""}`, id ? "PUT" : "POST", dados, modalUsuario, "Usuário salvo com sucesso");
});

function abrirProduto(id = null) {
  const p=produtos.find((item)=>item.id===id) || produtosDoProdutor.find((item)=>item.id===id); document.getElementById("formProdutoAdmin").reset(); produtoAdminId.value=id||"";
  document.getElementById("tituloProdutoAdmin").textContent=p?"Editar produto":"Novo produto";
  if(p){produtoAdminNome.value=p.nome_produto;produtoAdminProdutor.value=p.produtor_id;produtoAdminCategoria.value=p.categoria;produtoAdminPreco.value=p.preco;produtoAdminQuantidade.value=p.quantidade||"";produtoAdminUnidade.value=p.unidade||"";produtoAdminDescricao.value=p.descricao||"";}
  modalProduto.show();
}

document.getElementById("formProdutoAdmin").addEventListener("submit", async(e)=>{e.preventDefault();const id=produtoAdminId.value;const dados={nome_produto:produtoAdminNome.value,produtor_id:produtoAdminProdutor.value,categoria:produtoAdminCategoria.value,preco:produtoAdminPreco.value,quantidade:produtoAdminQuantidade.value,unidade:produtoAdminUnidade.value,descricao:produtoAdminDescricao.value};await salvarAdmin(`/admin/produtos${id?`/${id}`:""}`,id?"PUT":"POST",dados,modalProduto,"Produto salvo com sucesso");});

async function salvarAdmin(caminho, metodo, dados, modal, sucesso) {
  try { const r=await fetchAutenticado(caminho,{method:metodo,headers:{"Content-Type":"application/json"},body:JSON.stringify(dados)});const resposta=await r.json();if(!r.ok)throw new Error(resposta.erro||"Erro ao salvar");modal.hide();alertaAdmin(sucesso);await carregarAdmin(); } catch(erro){alertaAdmin(erro.message,"danger");}
}

async function excluirUsuario(id){if(!confirm("Excluir este usuário e todos os produtos dele? Essa ação não pode ser desfeita."))return;await excluirAdmin(`/admin/produtores/${id}`,"Usuário excluído");}
async function excluirProdutoAdmin(id){if(!confirm("Excluir definitivamente este produto?"))return;await excluirAdmin(`/admin/produtos/${id}`,"Produto excluído");}
async function excluirAdmin(caminho,sucesso){try{const r=await fetchAutenticado(caminho,{method:"DELETE"});const dados=await r.json();if(!r.ok)throw new Error(dados.erro||"Erro ao excluir");alertaAdmin(dados.aviso ? `${sucesso}. ${dados.aviso}` : sucesso, dados.aviso ? "warning" : "success");await carregarAdmin();}catch(erro){alertaAdmin(erro.message,"danger");}}

carregarAdmin();
