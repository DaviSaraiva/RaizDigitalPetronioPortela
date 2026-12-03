document.querySelectorAll("[data-auth-link]").forEach((link) => {
  const autenticado = Boolean(obterToken());
  const admin = Boolean(obterProdutor()?.is_admin);
  link.href = autenticado ? (admin ? "admin.html" : "painel-produtor.html") : "login.html";
  link.innerHTML = autenticado
    ? (admin ? '<i class="bi bi-shield-lock me-1"></i> Administração' : '<i class="bi bi-grid me-1"></i> Meus produtos')
    : '<i class="bi bi-person-circle me-1"></i> Entrar';
});
