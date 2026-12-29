import networkx as nx
from pyvis.network import Network


def get_subgraph(G, account_id, hops=1):

    if account_id not in G:
        return nx.DiGraph()
    return nx.ego_graph(G, account_id, radius=hops, undirected=True)


def limit_nodes(sub, account_id, max_nodes=100):
    
    if sub.number_of_nodes() <= max_nodes:
        return sub
    edges = sorted(sub.edges(data=True), key=lambda e: e[2]["score"], reverse=True)
    keep = {account_id}
    for a, b, info in edges:
        if account_id in (a, b) and len(keep) < max_nodes:
            keep.update([a, b])
    return sub.subgraph(keep).copy()

def account_graph(tx, account_id):
    rows = tx[(tx["from_id"] == account_id) | (tx["to_id"] == account_id)]
    rows = rows.sort_values("score", ascending=False)
    pairs = rows.groupby(["from_id", "to_id"], as_index=False, sort=False).agg(
        n_tx=("score", "size"),
        score=("score", "first"),
        amount=("amount_paid", "first"),
        currency=("currency_paid", "first"),
        ts=("ts", "first"),
        kind=("payment_format", "first"),
    )
    return nx.from_pandas_edgelist(pairs, source="from_id", target="to_id",
                                   edge_attr=True, create_using=nx.DiGraph())


def risk_color(score):
    if score is None:
        return "lightgray"
    if score >= 70:
        return "red"
    if score >= 40:
        return "orange"
    return "lightblue"


def draw_account(G, account_id, risk):
    net = Network(height="500px", width="100%", directed=True, cdn_resources="in_line")
    net.barnes_hut(gravity=-5000, spring_length=150)
    for n in G.nodes:
        score = risk.get(n)
        color = risk_color(score)
        chosen = n == account_id
        net.add_node(n, label=n if chosen else n[-5:],
                     color={"background": color, "border": "black" if chosen else color},
                     borderWidth=5 if chosen else 1,
                     size=30 if chosen else 15,
                     title=f"บัญชี {n}\nคะแนน {'ไม่มี' if score is None else score}")
    for a, b, info in G.edges(data=True):
        line = "steelblue" if b == account_id else "purple"
        text = (f"{a} → {b}\nโอนทั้งหมด {info['n_tx']} รายการ\n"
                f"รายการใหญ่สุด: {info['amount']:,.2f} {info['currency']}\n"
                f"เวลา: {info['ts']}\nประเภท: {info['kind']}")
        net.add_edge(a, b, color=line, width=1 + info["score"] * 5, title=text)
    return net.generate_html()