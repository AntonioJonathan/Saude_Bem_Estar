# language: pt
Funcionalidade: Sistema Integrado de Saúde e Bem-Estar
  Como um usuário que busca manter uma rotina saudável sem fragmentação
  Quero centralizar treinos, alimentação, alertas e agendamentos em uma API única
  Para acompanhar minha evolução e me conectar com profissionais de saúde

  Cenário: Cadastro e login de usuário com proteção de senha (RF01 / RNF02)
    Dado que o usuário informa nome, e-mail válido e senha com pelo menos 6 caracteres
    Quando ele envia a requisição de cadastro para POST /autenticacao/usuarios
    E realiza login em POST /autenticacao/login com suas credenciais
    Então o sistema armazena a senha em formato hash PBKDF2 no banco de dados
    E retorna um token JWT Bearer válido para acesso às rotas protegidas

  Cenário: Registro de treino e conclusão na rotina diária (RF02)
    Dado que o usuário está autenticado no sistema
    Quando ele registra um novo treino em POST /treinos com gasto calórico válido
    E marca o treino como concluído em PATCH /treinos/{id}/concluir
    Então o sistema atualiza o status do treino para concluído
    E contabiliza o gasto calórico no balanço diário do usuário

  Cenário: Registro de refeição e visualização do Painel Único (RF02 / RF03)
    Dado que o usuário possui treinos, refeições e compromissos cadastrados na mesma data
    Quando ele consulta GET /painel informando a data desejada
    Então o sistema retorna treinos, refeições, agendamentos e alertas consolidados
    E calcula corretamente a ingestão calórica, o gasto calórico e o balanço líquido

  Cenário: Solicitação e confirmação de agendamento profissional (RF04)
    Dado que existe um profissional de saúde cadastrado no sistema
    Quando o usuário solicita um horário disponível em POST /agendamentos
    Então o sistema cria o agendamento com status "Pendente" e mensagem "Aguardando Confirmação"
    E gera uma notificação automática para o profissional em GET /notificacoes
    Quando o profissional confirma o atendimento em PATCH /agendamentos/{id}/confirmar
    Então o status do agendamento é atualizado para "Confirmado"

  Cenário: Geração automática de alertas organizacionais diários (RF05)
    Dado que o usuário possui um treino pendente e nenhuma refeição registrada no dia
    Quando ele consulta GET /alertas para a data atual
    Então o sistema retorna alertas priorizados para pendências de treino e diário alimentar