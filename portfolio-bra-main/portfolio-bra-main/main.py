from flask import Flask, render_template, request, redirect

app = Flask(__name__)

# Rota principal para exibir a página e processar cliques/feedback
@app.route('/', methods=['GET', 'POST'])
def index():
    # Variáveis para controlar qual projeto deve aparecer
    button_python = None
    button_discord = None
    button_html = None
    button_db = None

    if request.method == 'POST':
        # Verifica se o usuário clicou em algum dos botões de projeto
        button_python = request.form.get('button_python')
        button_discord = request.form.get('button_discord')
        button_html = request.form.get('button_html')
        button_db = request.form.get('button_db')

        # Captura as informações do formulário de feedback (se preenchido)
        email = request.form.get('email')
        text = request.form.get('text')

        if email and text:
            # Aqui você pode salvar ou processar o feedback recebido
            print(f"Feedback recebido de {email}: {text}")
            return redirect('/')

    # Renderiza a página enviando o estado de cada botão
    return render_template(
        'index.html',
        button_python=button_python,
        button_discord=button_discord,
        button_html=button_html,
        button_db=button_db
    )

if __name__ == "__main__":
    app.run(debug=True)