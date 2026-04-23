import sqlite3
import random
import uuid
from datetime import datetime, timedelta

def seed():
    conn = sqlite3.connect('data/comparador.db')
    conn.row_factory = sqlite3.Row
    
    products = conn.execute("SELECT id, display_name FROM products").fetchall()
    
    if not products:
        print("Nenhum produto encontrado no banco. Rode 'python -m comparador track' primeiro.")
        return

    print(f"Gerando histórico realista para {len(products)} produtos...")

    for p in products:
        pid = p['id']
        name = p['display_name']
        
        # Encontra o melhor listing para ser a "base"
        listing = conn.execute(
            "SELECT id, site, current_price FROM listings l "
            "LEFT JOIN (SELECT listing_id, price as current_price FROM price_snapshots GROUP BY listing_id HAVING MAX(fetched_at)) ps "
            "ON ps.listing_id = l.id "
            "WHERE product_id = ? AND link_status IN ('auto', 'confirmed') "
            "ORDER BY match_score DESC LIMIT 1", (pid,)
        ).fetchone()
        
        if not listing:
            continue
            
        lid = listing['id']
        site = listing['site']
        
        # Preço base (se não tiver, chuta um baseado no nome)
        base_price = 5000.0
        if 'iPhone' in name: base_price = 7000.0
        elif 'Galaxy' in name: base_price = 6000.0
        elif 'PlayStation' in name: base_price = 3800.0
        elif 'Echo' in name: base_price = 350.0
        elif 'Monitor' in name: base_price = 2200.0
        
        current_price = base_price
        
        # Limpa histórico antigo do SEED para não duplicar se rodar de novo
        conn.execute("DELETE FROM price_snapshots WHERE listing_id = ? AND fetched_at < ?", 
                     (lid, datetime.utcnow().isoformat()))
        
        # Gera ~150 pontos no último ano
        now = datetime.utcnow()
        points = []
        for i in range(150, 0, -1):
            date = now - timedelta(days=i * 2.4) # Espaçamento de ~2.4 dias
            
            # Random walk: variação de -2% a +2%
            change = random.uniform(-0.02, 0.022) # Leve tendência de alta/inflação
            current_price = current_price * (1 + change)
            
            # Eventos de promoção (queda brusca de 10-15%)
            if random.random() < 0.05:
                current_price *= 0.85
            
            points.append((lid, round(current_price, 2), date.isoformat()))
            
        conn.executemany(
            "INSERT INTO price_snapshots (listing_id, price, fetched_at) VALUES (?, ?, ?)",
            points
        )
        print(f"  - {name}: 150 pontos gerados via {site}")

    conn.commit()
    conn.close()
    print("\nPronto! O histórico 'da vida real' foi gerado.")

if __name__ == "__main__":
    seed()
