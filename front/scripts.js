/*
  --------------------------------------------------------------------------------------
  Endereço base da API e estado compartilhado da aplicação
  --------------------------------------------------------------------------------------
*/
const API = 'http://127.0.0.1:5000';

// nomes dos cursos do catálogo (usados para validar o que o usuário digita)
let cursosCatalogo = [];

// sugestões exibidas na busca de curso e a que está destacada pelo teclado
let sugestoesAtuais = [];
let sugestaoDestacada = -1;

// máximo de sugestões exibidas na busca de curso (a lista tem rolagem)
const MAX_SUGESTOES = 30;

// cursos escolhidos para a simulação (no máximo MAX_CURSOS)
let cursosEscolhidos = [];

// UFs com região e municípios, para montar os filtros de local
let ufsCatalogo = [];

// resultado da última simulação e faixa selecionada no resumo
let ofertasSimuladas = [];
let faixaAtual = '';

// limite de cursos por simulação (o mesmo validado pela API)
const MAX_CURSOS = 10;

// rótulos exibidos para cada faixa de chance
const FAIXAS = {
  alta: 'Chance alta',
  media: 'Chance média',
  baixa: 'Chance baixa',
  sem_chance: 'Não há chance',
  inelegivel: 'Nota mínima não atingida',
};


/*
  --------------------------------------------------------------------------------------
  Função para obter a lista de cursos do catálogo via requisição GET (GET /cursos)
  --------------------------------------------------------------------------------------
*/
const carregarCursos = async () => {
  const url = `${API}/cursos`;
  return fetch(url, { method: 'get' })
    .then((response) => response.json())
    .then((data) => {
      preencherCursos(data.cursos);
    })
    .catch((error) => {
      console.error('Error:', error);
      mostrarAviso('Não foi possível carregar os cursos.', true);
    });
};


/*
  --------------------------------------------------------------------------------------
  Função para guardar a lista de cursos usada pela busca
  --------------------------------------------------------------------------------------
*/
const preencherCursos = (cursos) => {
  cursosCatalogo = cursos.map((curso) => curso.nome);
};


/*
  --------------------------------------------------------------------------------------
  Função para normalizar um texto para a busca (sem acentos e em minúsculas)
  --------------------------------------------------------------------------------------
*/
const normalizarTexto = (texto) => texto
  .normalize('NFD')
  .replace(/[\u0300-\u036f]/g, '')
  .toLowerCase()
  .trim();


/*
  --------------------------------------------------------------------------------------
  Função para filtrar os cursos pelo texto digitado e mostrar as sugestões; vêm primeiro
  os cursos que começam com o texto, depois os que têm uma palavra começando com ele
  ("produ" acha ENGENHARIA DE PRODUÇÃO) e por fim os que apenas o contêm
  --------------------------------------------------------------------------------------
*/
const filtrarCursos = () => {
  const termo = normalizarTexto(document.getElementById('campoCurso').value);
  if (!termo) {
    fecharSugestoes();
    return;
  }

  const relevancia = (curso) => {
    const nome = normalizarTexto(curso);
    if (nome.startsWith(termo)) return 0;
    if (nome.split(/[^a-z0-9]+/).some((palavra) => palavra.startsWith(termo))) return 1;
    return nome.includes(termo) ? 2 : -1;
  };

  sugestoesAtuais = cursosCatalogo
    .filter((curso) => !cursosEscolhidos.includes(curso))
    .map((curso) => ({ curso, nota: relevancia(curso) }))
    .filter((item) => item.nota >= 0)
    .sort((a, b) => a.nota - b.nota || a.curso.localeCompare(b.curso, 'pt-BR'))
    .map((item) => item.curso)
    .slice(0, MAX_SUGESTOES);
  sugestaoDestacada = sugestoesAtuais.length ? 0 : -1;
  renderizarSugestoes();
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar a lista de sugestões abaixo do campo de curso
  --------------------------------------------------------------------------------------
*/
const renderizarSugestoes = () => {
  const lista = document.getElementById('sugestoesCursos');
  lista.innerHTML = '';

  if (!sugestoesAtuais.length) {
    const vazio = document.createElement('li');
    vazio.className = 'sugestao-vazia';
    vazio.textContent = 'Nenhum curso encontrado';
    lista.appendChild(vazio);
  }

  sugestoesAtuais.forEach((curso, indice) => {
    const item = document.createElement('li');
    item.className = 'sugestao';
    item.setAttribute('role', 'option');
    item.textContent = curso;
    if (indice === sugestaoDestacada) item.classList.add('ativa');
    // mousedown em vez de click: dispara antes do blur do campo fechar a lista
    item.onmousedown = (evento) => {
      evento.preventDefault();
      selecionarCurso(curso);
    };
    lista.appendChild(item);
  });

  lista.hidden = false;
  document.getElementById('campoCurso').setAttribute('aria-expanded', 'true');
};


/*
  --------------------------------------------------------------------------------------
  Função para esconder a lista de sugestões
  --------------------------------------------------------------------------------------
*/
const fecharSugestoes = () => {
  sugestoesAtuais = [];
  sugestaoDestacada = -1;
  document.getElementById('sugestoesCursos').hidden = true;
  document.getElementById('campoCurso').setAttribute('aria-expanded', 'false');
};


/*
  --------------------------------------------------------------------------------------
  Função para tratar as teclas no campo de curso: setas navegam pelas sugestões,
  Enter escolhe e Esc fecha a lista
  --------------------------------------------------------------------------------------
*/
const navegarSugestoes = (evento) => {
  const aberta = !document.getElementById('sugestoesCursos').hidden;

  if (evento.key === 'ArrowDown' && aberta && sugestoesAtuais.length) {
    evento.preventDefault();
    sugestaoDestacada = (sugestaoDestacada + 1) % sugestoesAtuais.length;
    renderizarSugestoes();
  } else if (evento.key === 'ArrowUp' && aberta && sugestoesAtuais.length) {
    evento.preventDefault();
    sugestaoDestacada = (sugestaoDestacada - 1 + sugestoesAtuais.length) % sugestoesAtuais.length;
    renderizarSugestoes();
  } else if (evento.key === 'Enter') {
    evento.preventDefault();
    if (aberta && sugestaoDestacada >= 0) {
      selecionarCurso(sugestoesAtuais[sugestaoDestacada]);
    } else {
      adicionarCurso();
    }
  } else if (evento.key === 'Escape') {
    fecharSugestoes();
  }
};


/*
  --------------------------------------------------------------------------------------
  Função para adicionar à simulação o curso escolhido na lista de sugestões
  --------------------------------------------------------------------------------------
*/
const selecionarCurso = (curso) => {
  document.getElementById('campoCurso').value = curso;
  fecharSugestoes();
  adicionarCurso();
};


/*
  --------------------------------------------------------------------------------------
  Função para adicionar o curso digitado à lista de cursos escolhidos; aceita o nome
  sem acentos e, se o texto corresponder a uma única sugestão, usa essa sugestão
  --------------------------------------------------------------------------------------
*/
const adicionarCurso = () => {
  const campo = document.getElementById('campoCurso');
  const digitado = normalizarTexto(campo.value);
  if (!digitado) return;

  let curso = cursosCatalogo.find((nome) => normalizarTexto(nome) === digitado);
  if (!curso) {
    const parecidos = cursosCatalogo.filter((nome) => normalizarTexto(nome).includes(digitado));
    if (parecidos.length === 1) [curso] = parecidos;
  }
  if (!curso) {
    mostrarAviso('Escolha um curso da lista de sugestões.', true);
    return;
  }
  if (cursosEscolhidos.includes(curso)) {
    mostrarAviso('Esse curso já foi adicionado.', true);
    return;
  }
  if (cursosEscolhidos.length >= MAX_CURSOS) {
    mostrarAviso(`Escolha no máximo ${MAX_CURSOS} cursos.`, true);
    return;
  }

  cursosEscolhidos.push(curso);
  campo.value = '';
  fecharSugestoes();
  renderizarCursosEscolhidos();
};


/*
  --------------------------------------------------------------------------------------
  Função para remover um curso da lista de cursos escolhidos
  --------------------------------------------------------------------------------------
*/
const removerCurso = (curso) => {
  cursosEscolhidos = cursosEscolhidos.filter((nome) => nome !== curso);
  renderizarCursosEscolhidos();
};


/*
  --------------------------------------------------------------------------------------
  Função para remover todos os cursos escolhidos
  --------------------------------------------------------------------------------------
*/
const limparCursos = () => {
  cursosEscolhidos = [];
  renderizarCursosEscolhidos();
  document.getElementById('campoCurso').focus();
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar os cursos escolhidos como etiquetas removíveis, atualizar o
  contador e mostrar o botão de limpar quando houver cursos
  --------------------------------------------------------------------------------------
*/
const renderizarCursosEscolhidos = () => {
  const area = document.getElementById('cursosEscolhidos');
  area.innerHTML = '';

  const total = cursosEscolhidos.length;
  document.getElementById('cursosContador').textContent = total
    ? `(${total} de ${MAX_CURSOS})`
    : `(até ${MAX_CURSOS})`;
  document.getElementById('botaoLimparCursos').hidden = total === 0;
  cursosEscolhidos.forEach((curso) => {
    const etiqueta = document.createElement('span');
    etiqueta.className = 'etiqueta';
    etiqueta.textContent = curso;

    const remover = document.createElement('button');
    remover.type = 'button';
    remover.className = 'etiqueta-remover';
    remover.setAttribute('aria-label', `Remover ${curso}`);
    remover.innerHTML = '&times;';
    remover.onclick = () => removerCurso(curso);

    etiqueta.appendChild(remover);
    area.appendChild(etiqueta);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para obter as modalidades de concorrência via requisição GET (GET /modalidades)
  --------------------------------------------------------------------------------------
*/
const carregarModalidades = async () => {
  const url = `${API}/modalidades`;
  return fetch(url, { method: 'get' })
    .then((response) => response.json())
    .then((data) => {
      preencherModalidades(data.modalidades);
    })
    .catch((error) => {
      console.error('Error:', error);
      mostrarAviso('Não foi possível carregar as modalidades.', true);
    });
};


/*
  --------------------------------------------------------------------------------------
  Função para preencher o select de modalidades
  --------------------------------------------------------------------------------------
*/
const preencherModalidades = (modalidades) => {
  const select = document.getElementById('campoModalidade');
  select.innerHTML = '';
  modalidades.forEach((modalidade) => {
    const opcao = document.createElement('option');
    opcao.value = modalidade.codigo;
    opcao.textContent = modalidade.descricao;
    select.appendChild(opcao);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para obter regiões, UFs e municípios via requisição GET (GET /locais)
  --------------------------------------------------------------------------------------
*/
const carregarLocais = async () => {
  const url = `${API}/locais`;
  return fetch(url, { method: 'get' })
    .then((response) => response.json())
    .then((data) => {
      preencherRegioes(data.regioes);
      ufsCatalogo = data.ufs;
      preencherUfs();
    })
    .catch((error) => {
      console.error('Error:', error);
      mostrarAviso('Não foi possível carregar os locais.', true);
    });
};


/*
  --------------------------------------------------------------------------------------
  Função para preencher o select de regiões
  --------------------------------------------------------------------------------------
*/
const preencherRegioes = (regioes) => {
  const select = document.getElementById('campoRegiao');
  select.innerHTML = '<option value="">Brasil inteiro</option>';
  regioes.forEach((regiao) => {
    const opcao = document.createElement('option');
    opcao.value = regiao;
    opcao.textContent = regiao;
    select.appendChild(opcao);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para preencher o select de UFs, limitado à região escolhida
  --------------------------------------------------------------------------------------
*/
const preencherUfs = () => {
  const regiao = document.getElementById('campoRegiao').value;
  const select = document.getElementById('campoUf');
  select.innerHTML = '<option value="">Todas</option>';
  ufsCatalogo
    .filter((uf) => !regiao || uf.regiao === regiao)
    .forEach((uf) => {
      const opcao = document.createElement('option');
      opcao.value = uf.sigla;
      opcao.textContent = uf.sigla;
      select.appendChild(opcao);
    });
  preencherMunicipios();
};


/*
  --------------------------------------------------------------------------------------
  Função para preencher o select de municípios da UF escolhida
  --------------------------------------------------------------------------------------
*/
const preencherMunicipios = () => {
  const sigla = document.getElementById('campoUf').value;
  const select = document.getElementById('campoMunicipio');
  select.innerHTML = '<option value="">Todos</option>';
  select.disabled = !sigla;

  const uf = ufsCatalogo.find((item) => item.sigla === sigla);
  if (!uf) return;
  uf.municipios.forEach((municipio) => {
    const opcao = document.createElement('option');
    opcao.value = municipio;
    opcao.textContent = municipio;
    select.appendChild(opcao);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para montar o corpo da simulação a partir do formulário; devolve null e avisa
  o usuário quando algum campo é inválido
  --------------------------------------------------------------------------------------
*/
const montarSimulacao = () => {
  const campos = {
    nota_linguagens: 'notaLinguagens',
    nota_humanas: 'notaHumanas',
    nota_natureza: 'notaNatureza',
    nota_matematica: 'notaMatematica',
    nota_redacao: 'notaRedacao',
  };

  const corpo = {};
  for (const [chave, id] of Object.entries(campos)) {
    const valor = document.getElementById(id).value;
    const nota = Number(valor);
    if (valor === '' || Number.isNaN(nota) || nota < 0 || nota > 1000) {
      mostrarAviso('Informe as 5 notas, de 0 a 1000.', true);
      return null;
    }
    corpo[chave] = nota;
  }

  if (!cursosEscolhidos.length) {
    mostrarAviso('Adicione pelo menos um curso.', true);
    return null;
  }

  corpo.cursos = cursosEscolhidos;
  corpo.modalidade = document.getElementById('campoModalidade').value;
  corpo.regiao = document.getElementById('campoRegiao').value || null;
  corpo.uf = document.getElementById('campoUf').value || null;
  corpo.municipio = document.getElementById('campoMunicipio').value || null;
  return corpo;
};


/*
  --------------------------------------------------------------------------------------
  Função para simular as chances do candidato via requisição POST (POST /simulacao)
  --------------------------------------------------------------------------------------
*/
const simularChances = async () => {
  const corpo = montarSimulacao();
  if (!corpo) return;

  const botao = document.getElementById('botaoSimular');
  botao.disabled = true;
  botao.textContent = 'Simulando...';

  const url = `${API}/simulacao`;
  return fetch(url, {
    method: 'post',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corpo),
  })
    .then((response) => response.json().then((data) => ({ status: response.status, data })))
    .then(({ status, data }) => {
      if (status === 200) {
        renderizarResultado(data);
      } else {
        limparResultado();
        mostrarAviso(data.mensagem || 'Não foi possível simular as chances.', true);
      }
    })
    .catch((error) => {
      console.error('Error:', error);
      limparResultado();
      mostrarAviso('Não foi possível simular as chances.', true);
    })
    .finally(() => {
      botao.disabled = false;
      botao.textContent = 'Simular chances';
    });
};


/*
  --------------------------------------------------------------------------------------
  Função para limpar e esconder o bloco de resultado, para não deixar na tela as ofertas
  de uma simulação anterior quando a nova não encontra resultados
  --------------------------------------------------------------------------------------
*/
const limparResultado = () => {
  ofertasSimuladas = [];
  faixaAtual = '';
  document.getElementById('resultadoTotal').textContent = '';
  document.getElementById('resumoFaixas').innerHTML = '';
  document.getElementById('listaOfertas').innerHTML = '';
  document.getElementById('mensagemVazia').hidden = true;
  document.getElementById('resultado').hidden = true;
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar o resultado da simulação: total, resumo por faixa e ofertas
  --------------------------------------------------------------------------------------
*/
const renderizarResultado = (data) => {
  ofertasSimuladas = data.ofertas;
  faixaAtual = '';

  const total = document.getElementById('resultadoTotal');
  total.textContent = data.total > data.ofertas.length
    ? `${data.total} ofertas encontradas; mostrando as ${data.ofertas.length} de maior chance.`
    : `${data.total} ofertas encontradas, da maior para a menor chance.`;

  renderizarResumo(data.resumo);
  renderizarOfertas();

  const resultado = document.getElementById('resultado');
  resultado.hidden = false;
  resultado.scrollIntoView({ behavior: 'smooth' });
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar a contagem de ofertas por faixa; clicar em uma faixa filtra a lista
  --------------------------------------------------------------------------------------
*/
const renderizarResumo = (resumo) => {
  const area = document.getElementById('resumoFaixas');
  area.innerHTML = '';
  Object.entries(FAIXAS).forEach(([faixa, rotulo]) => {
    const cartao = document.createElement('button');
    cartao.type = 'button';
    cartao.className = `resumo-cartao ${classeFaixa(faixa)}`;
    cartao.dataset.faixa = faixa;
    cartao.innerHTML = `
      <span class="resumo-numero">${resumo[faixa]}</span>
      <span class="resumo-rotulo">${rotulo}</span>`;
    cartao.onclick = () => aplicarFiltroFaixa(faixa);
    area.appendChild(cartao);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para filtrar a lista pela faixa clicada (clicar de novo remove o filtro)
  --------------------------------------------------------------------------------------
*/
const aplicarFiltroFaixa = (faixa) => {
  faixaAtual = faixaAtual === faixa ? '' : faixa;
  document.querySelectorAll('.resumo-cartao').forEach((cartao) => {
    cartao.classList.toggle('ativa', cartao.dataset.faixa === faixaAtual);
  });
  renderizarOfertas();
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar as ofertas simuladas como cartões, respeitando o filtro de faixa
  --------------------------------------------------------------------------------------
*/
const renderizarOfertas = () => {
  const lista = document.getElementById('listaOfertas');
  const ofertas = ofertasSimuladas.filter((oferta) => !faixaAtual || oferta.faixa === faixaAtual);

  lista.innerHTML = '';
  document.getElementById('mensagemVazia').hidden = ofertas.length > 0;

  ofertas.forEach((oferta) => {
    const percentual = Math.round(oferta.chance * 100);
    const diferenca = oferta.nota_ponderada - oferta.nota_corte;
    const sinal = diferenca >= 0 ? '+' : '−';

    const cartao = document.createElement('article');
    cartao.className = `oferta ${classeFaixa(oferta.faixa)}`;
    cartao.innerHTML = `
      <div class="oferta-topo">
        <div>
          <h3>${escaparHtml(oferta.curso)}</h3>
          <p class="oferta-instituicao">
            <strong>${escaparHtml(oferta.sigla_ies)}</strong> · ${escaparHtml(oferta.instituicao)}
          </p>
          <p class="texto-suave">
            ${escaparHtml(oferta.campus)} · ${escaparHtml(oferta.municipio)}/${oferta.uf}
            · ${escaparHtml(oferta.grau)} · ${escaparHtml(oferta.turno)}
          </p>
        </div>
        <div class="oferta-chance">
          <span class="oferta-percentual">${semProbabilidade(oferta.faixa) ? '—' : `${percentual}%`}</span>
          <span class="selo">${FAIXAS[oferta.faixa]}</span>
        </div>
      </div>
      <div class="barra"><div class="barra-valor"></div></div>
      <dl class="oferta-dados">
        <div><dt>Sua nota</dt><dd>${oferta.nota_ponderada.toFixed(1)}</dd></div>
        <div><dt>Corte 2025</dt><dd>${oferta.nota_corte.toFixed(1)}</dd></div>
        <div><dt>Diferença</dt><dd>${sinal}${Math.abs(diferenca).toFixed(1)}</dd></div>
        <div><dt>Vagas</dt><dd>${oferta.vagas}</dd></div>
        <div><dt>Candidatos/vaga</dt><dd>${oferta.concorrencia.toFixed(1)}</dd></div>
      </dl>
      ${oferta.motivo ? `<p class="oferta-motivo">${escaparHtml(oferta.motivo)}</p>` : ''}`;
    cartao.querySelector('.barra-valor').style.width = `${percentual}%`;
    lista.appendChild(cartao);
  });
};


/*
  --------------------------------------------------------------------------------------
  Função para obter a classe CSS de uma faixa (sem_chance vira faixa-sem-chance)
  --------------------------------------------------------------------------------------
*/
const classeFaixa = (faixa) => `faixa-${faixa.replace('_', '-')}`;


/*
  --------------------------------------------------------------------------------------
  Função para saber se a faixa é decidida por regra, sem probabilidade do modelo
  (notas mínimas não atingidas ou nota muito abaixo do corte)
  --------------------------------------------------------------------------------------
*/
const semProbabilidade = (faixa) => faixa === 'inelegivel' || faixa === 'sem_chance';


/*
  --------------------------------------------------------------------------------------
  Função para escapar texto antes de inserir em HTML
  --------------------------------------------------------------------------------------
*/
const escaparHtml = (texto) => {
  const div = document.createElement('div');
  div.textContent = texto;
  return div.innerHTML;
};


/*
  --------------------------------------------------------------------------------------
  Função para mostrar um aviso temporário (toast); erro = true destaca o aviso
  --------------------------------------------------------------------------------------
*/
const mostrarAviso = (mensagem, erro = false) => {
  const toast = document.getElementById('aviso');

  const novaToast = document.createElement('div');
  novaToast.className = 'toast';
  if (erro) novaToast.className += ' erro';
  novaToast.textContent = mensagem;
  setTimeout(() => {
    novaToast.className += ' fadeOut';
    setTimeout(() => {
      novaToast.remove();
    }, 3000);
  }, 3000);
  toast.appendChild(novaToast);
};


/*
  --------------------------------------------------------------------------------------
  Registro de eventos: filtros de local encadeados e busca no campo de curso
  --------------------------------------------------------------------------------------
*/
document.getElementById('campoRegiao').addEventListener('change', preencherUfs);
document.getElementById('campoUf').addEventListener('change', preencherMunicipios);

const campoCurso = document.getElementById('campoCurso');
campoCurso.addEventListener('input', filtrarCursos);
campoCurso.addEventListener('focus', filtrarCursos);
campoCurso.addEventListener('keydown', navegarSugestoes);
// fecha a lista ao sair do campo (a escolha com o mouse usa mousedown, antes do blur)
campoCurso.addEventListener('blur', fecharSugestoes);


/*
  --------------------------------------------------------------------------------------
  Função para carregar os dados iniciais da tela
  --------------------------------------------------------------------------------------
*/
const iniciar = async () => {
  await Promise.all([carregarCursos(), carregarModalidades(), carregarLocais()]);
};

iniciar();
