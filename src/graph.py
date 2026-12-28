import networkx as nx


def get_subgraph(G, account_id, hops=1):
    """ตัดกราฟเฉพาะรอบบัญชีที่เลือก hops คือจำนวนชั้น"""
    if account_id not in G:
        return nx.DiGraph()
    return nx.ego_graph(G, account_id, radius=hops, undirected=True)


def limit_nodes(sub, account_id, max_nodes=100):
    """จำกัดจำนวนจุด เก็บเพื่อนบ้านที่ติดกับบัญชีที่เลือก เส้น score สูงก่อน"""
    if sub.number_of_nodes() <= max_nodes:
        return sub
    edges = sorted(sub.edges(data=True), key=lambda e: e[2]["score"], reverse=True)
    keep = {account_id}
    for a, b, info in edges:
        if account_id in (a, b) and len(keep) < max_nodes:
            keep.update([a, b])
    return sub.subgraph(keep).copy()
