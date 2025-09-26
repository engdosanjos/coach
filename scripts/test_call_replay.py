import requests, time, json

BASE = "http://localhost:8000"
call_id = "demo123"

turns = [
  {"call_id": call_id, "timestamp": time.time(), "speaker":"vendedor", "text":"Olá, aqui é da Dos Anjos Engenharia.", "lang":"pt-BR"},
  {"call_id": call_id, "timestamp": time.time(), "speaker":"cliente",  "text":"Sou da recepção, não decido essas coisas.", "lang":"pt-BR"},
  {"call_id": call_id, "timestamp": time.time(), "speaker":"vendedor", "text":"Perfeito, quem costuma avaliar laudos e NR?", "lang":"pt-BR"},
  {"call_id": call_id, "timestamp": time.time(), "speaker":"cliente",  "text":"Fale com o gerente de manutenção. O e-mail é manutencao@vitalife.com.br", "lang":"pt-BR"},
  {"call_id": call_id, "timestamp": time.time(), "speaker":"cliente",  "text":"Mas geralmente o preço é um problema aqui.", "lang":"pt-BR"}
]

for t in turns:
    r = requests.post(f"{BASE}/coach/turn", json=t)
    print(r.status_code, r.text)

print("Timeline:")
print(requests.get(f"{BASE}/coach/{call_id}/timeline").json())
