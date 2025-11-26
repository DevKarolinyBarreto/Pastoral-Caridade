import tkinter as tk
from tkinter import messagebox
import json
from datetime import datetime, timedelta

# Nome do arquivo onde o estoque será salvo
NOME_ARQUIVO = "estoque_validades_mm_aaaa.json"

# Alimentos permitidos, inicializados com listas vazias para os lotes
ESTOQUE_PADRAO = {
    "arroz": [],
    "feijão": [],
    "macarrão": [],
    "óleo": [],
    "molho de tomate": [],
    "açúcar": [],
    "sal": [],
    "farinha": []
}

# Variável global que irá armazenar o estoque
estoque = {}
# Mapeamento do Listbox para a estrutura de dados: {índice_listbox: (alimento_key, índice_do_lote)}
# Usado para garantir que a exclusão/edição no Listbox afete o lote correto
listbox_map = {} 

# --- FUNÇÕES DE PERSISTÊNCIA (JSON) ---

def carregar_estoque():
    """Tenta carregar o estoque do arquivo JSON. Se falhar, usa o padrão."""
    global estoque
    try:
        with open(NOME_ARQUIVO, 'r') as f:
            estoque_carregado = json.load(f)
            
            # Garante que todos os itens padrão estejam presentes
            for item in ESTOQUE_PADRAO.keys():
                 if item not in estoque_carregado:
                    estoque_carregado[item] = []

            estoque = estoque_carregado
            print(f"✅ Estoque carregado com sucesso de {NOME_ARQUIVO}.")
    except FileNotFoundError:
        estoque = ESTOQUE_PADRAO.copy()
        salvar_estoque()
        print(f"⚠️ Arquivo não encontrado. Criado novo estoque padrão.")
    except Exception as e:
        messagebox.showerror("Erro de Carregamento", f"Erro ao carregar o estoque: {e}")
        estoque = ESTOQUE_PADRAO.copy()
        
def salvar_estoque():
    """Salva o dicionário 'estoque' no arquivo JSON."""
    try:
        with open(NOME_ARQUIVO, 'w') as f:
            json.dump(estoque, f, indent=4)
        print(f"💾 Estoque salvo com sucesso em {NOME_ARQUIVO}.")
    except Exception as e:
        messagebox.showerror("Erro de Salvamento", f"Não foi possível salvar o estoque: {e}")

# --- FUNÇÕES DE LÓGICA E GUI ---

def atualizar_display_estoque():
    """Limpa e preenche o Listbox com os dados atuais do estoque, item por item."""
    listbox_estoque.delete(0, tk.END)
    listbox_map.clear()
    listbox_index = 0

    for alimento, lotes in estoque.items():
        # Filtra e ordena os lotes por validade (mais antigos primeiro: MM/AAAA)
        lotes_ordenados = sorted(lotes, key=lambda x: x['validade']) 

        for i, lote in enumerate(lotes_ordenados):
            validade_str = lote['validade'] # Formato MM/AAAA
            quantidade = lote['quantidade']
            
            # Tenta verificar se está vencido (Considera o último dia do mês/ano)
            status = "🟢 OK"
            try:
                # 1. Converte MM/AAAA para o último dia do mês de validade
                mes, ano = map(int, validade_str.split('/'))
                
                # Define o limite de validade como o último dia do mês
                if mes == 12:
                    limite_validade = datetime(ano, mes, 31)
                else:
                    # Encontra o primeiro dia do próximo mês e subtrai um dia
                    limite_validade = datetime(ano, mes + 1, 1) - timedelta(days=1)
                
                data_atual = datetime.now()
                
                if limite_validade < data_atual:
                    status = "🔴 VENCIDO"
                elif (limite_validade - data_atual).days <= 60: # Alerta para 60 dias (2 meses)
                    status = "🟡 Perto do Vencimento"
            except:
                 status = "⚠️ Data Inválida"

            display_text = f"{alimento.capitalize()} | Qtd: {quantidade} | Validade: {validade_str} | {status}"
            listbox_estoque.insert(tk.END, display_text)
            
            # Mapeia o índice do Listbox para a chave do alimento e o índice do lote
            listbox_map[listbox_index] = (alimento, i)
            listbox_index += 1

def obter_selecao():
    """Retorna a chave do alimento e o índice do lote selecionado no Listbox."""
    try:
        indice_selecionado = listbox_estoque.curselection()[0]
        return listbox_map.get(indice_selecionado) 
    except IndexError:
        messagebox.showwarning("Aviso", "Por favor, selecione um lote na lista.")
        return None

def validar_data_mm_aaaa(data_str):
    """Verifica se a string está no formato MM/AAAA e se é uma data válida."""
    if len(data_str) != 7 or data_str[2] != '/':
        return False
    try:
        mes, ano = map(int, data_str.split('/'))
        # Garante que o mês é válido e o ano não está no passado
        if not (1 <= mes <= 12) or ano < (datetime.now().year - 1): 
            return False
        return True
    except ValueError:
        return False

def adicionar_novo_lote():
    """Adiciona um novo lote (quantidade + validade MM/AAAA) ao estoque."""
    alimento_key = alimento_selecionado.get().lower()
    quantidade_str = entrada_quantidade.get()
    validade_str = entrada_validade.get()

    if alimento_key not in estoque:
        messagebox.showerror("Erro", f"Alimento '{alimento_key}' não é um dos alimentos padrão.")
        return

    if not validar_data_mm_aaaa(validade_str):
        messagebox.showerror("Erro", "Formato de data inválido. Use **MM/AAAA** (Ex: 12/2025).")
        return

    try:
        quantidade = int(quantidade_str)
        if quantidade <= 0:
            messagebox.showerror("Erro", "A quantidade deve ser positiva.")
            return

        novo_lote = {
            "quantidade": quantidade,
            "validade": validade_str # Salva no formato MM/AAAA
        }

        estoque[alimento_key].append(novo_lote)
        salvar_estoque()
        atualizar_display_estoque()
        messagebox.showinfo("Sucesso", f"Novo lote de {alimento_key.capitalize()} adicionado.")
        
    except ValueError:
         messagebox.showerror("Erro", "Quantidade inválida. Use apenas números inteiros.")
    finally:
        entrada_quantidade.delete(0, tk.END)
        entrada_validade.delete(0, tk.END)

def deletar_lote_selecionado():
    """Remove o lote (item individual) selecionado no Listbox."""
    selecao = obter_selecao()
    if not selecao: return

    alimento_key, indice_do_lote = selecao

    confirmar = messagebox.askyesno("Confirmar Exclusão", f"Tem certeza que deseja DELETAR o lote selecionado de {alimento_key.capitalize()}?")
    if confirmar:
        # Encontra o lote na lista original antes de remover
        lotes_ordenados = sorted(estoque[alimento_key], key=lambda x: x['validade'])
        lote_a_remover = lotes_ordenados[indice_do_lote]
        
        # Remove o lote da lista original (usando o objeto encontrado)
        estoque[alimento_key].remove(lote_a_remover)

        salvar_estoque()
        atualizar_display_estoque()
        messagebox.showinfo("Sucesso", f"Lote de {alimento_key.capitalize()} removido com sucesso.")

def editar_lote_selecionado():
    """Edita a quantidade e/ou a validade (MM/AAAA) do lote selecionado."""
    selecao = obter_selecao()
    if not selecao: return

    alimento_key, indice_do_lote = selecao
    quantidade_str = entrada_quantidade.get()
    validade_str = entrada_validade.get()

    if not quantidade_str and not validade_str:
        messagebox.showwarning("Aviso", "Preencha a quantidade e/ou a validade para editar.")
        return

    # Validação da nova data (se fornecida)
    if validade_str and not validar_data_mm_aaaa(validade_str):
        messagebox.showerror("Erro", "Formato de data inválido. Use **MM/AAAA** (Ex: 12/2025).")
        return

    try:
        # Encontra o lote na lista original
        lotes_ordenados = sorted(estoque[alimento_key], key=lambda x: x['validade'])
        lote_a_editar = lotes_ordenados[indice_do_lote]
        
        # 1. Edita a Quantidade (se fornecida)
        if quantidade_str:
            nova_quantidade = int(quantidade_str)
            if nova_quantidade < 0:
                messagebox.showerror("Erro", "A quantidade não pode ser negativa.")
                return
            lote_a_editar['quantidade'] = nova_quantidade

        # 2. Edita a Validade (se fornecida)
        if validade_str:
            lote_a_editar['validade'] = validade_str # Salva no formato MM/AAAA

        salvar_estoque()
        atualizar_display_estoque()
        messagebox.showinfo("Sucesso", f"Lote de {alimento_key.capitalize()} editado.")
        
    except ValueError:
         messagebox.showerror("Erro", "Quantidade inválida. Use apenas números inteiros.")
    finally:
        entrada_quantidade.delete(0, tk.END)
        entrada_validade.delete(0, tk.END)


# --- CONFIGURAÇÃO DA JANELA (TKINTER) ---


carregar_estoque()


janela = tk.Tk()
janela.title("🛒 Gestão de Estoque de Alimentos com Validade (MM/AAAA)")

frame_estoque = tk.LabelFrame(janela, text="Lotes em Estoque (Ordenado por Validade)", padx=5, pady=5)
frame_estoque.pack(padx=10, pady=10, fill="x")


listbox_estoque = tk.Listbox(frame_estoque, height=10, width=70)
listbox_estoque.pack(side=tk.LEFT, fill="both", expand=True)


scrollbar = tk.Scrollbar(frame_estoque, orient=tk.VERTICAL)
scrollbar.config(command=listbox_estoque.yview)
scrollbar.pack(side=tk.RIGHT, fill="y")
listbox_estoque.config(yscrollcommand=scrollbar.set)


frame_acoes = tk.LabelFrame(janela, text="Cadastro/Edição de Lote", padx=5, pady=5)
frame_acoes.pack(padx=10, pady=10, fill="x")


tk.Label(frame_acoes, text="Alimento:").grid(row=0, column=0, padx=5, pady=5, sticky="w")

alimento_selecionado = tk.StringVar(janela)
alimento_selecionado.set(list(ESTOQUE_PADRAO.keys())[0].capitalize()) # Valor inicial
entrada_alimento = tk.OptionMenu(frame_acoes, alimento_selecionado, *[a.capitalize() for a in ESTOQUE_PADRAO.keys()])
entrada_alimento.grid(row=0, column=1, columnspan=3, padx=5, pady=5, sticky="ew")


tk.Label(frame_acoes, text="Qtd:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
entrada_quantidade = tk.Entry(frame_acoes, width=10)
entrada_quantidade.grid(row=1, column=1, padx=5, pady=5, sticky="w")

tk.Label(frame_acoes, text="Validade (MM/AAAA):").grid(row=1, column=2, padx=5, pady=5, sticky="w")
entrada_validade = tk.Entry(frame_acoes, width=12)
entrada_validade.grid(row=1, column=3, padx=5, pady=5, sticky="w")


botao_adicionar = tk.Button(frame_acoes, text="➕ Adicionar NOVO LOTE", command=adicionar_novo_lote)
botao_adicionar.grid(row=2, column=0, columnspan=4, pady=5, sticky="ew")


botao_editar = tk.Button(frame_acoes, text="✏️ Editar Qtd/Validade do LOTE SELECIONADO", command=editar_lote_selecionado)
botao_editar.grid(row=3, column=0, columnspan=2, pady=5, sticky="ew")

botao_deletar = tk.Button(frame_acoes, text="🗑️ Deletar LOTE SELECIONADO", command=deletar_lote_selecionado, fg="red")
botao_deletar.grid(row=3, column=2, columnspan=2, pady=5, sticky="ew")


atualizar_display_estoque()

janela.mainloop()