import networkx as nx
from pyvis.network import Network
import pandas as pd
from itertools import combinations

TYPE_COLORS = {
    "Person": "#38BDF8",        # Glowing Sky Blue
    "Organization": "#F59E0B",  # Metallic Gold
    "Location": "#34D399"       # Emerald Accent
}

def build_network(entities_df: pd.DataFrame) -> nx.Graph:
    G = nx.Graph()
    if entities_df.empty:
        return G

    # Add nodes
    for (ent, etype), group in entities_df.groupby(["entity", "type"]):
        G.add_node(
            ent,
            entity_type=etype,
            mentions=len(group),
            records=sorted(group["record_id"].unique().tolist())
        )

    # Connect entities co-occurring in the same FIR record
    for rec_id, group in entities_df.groupby("record_id"):
        date_val = group["date"].iloc[0]
        nodes = group["entity"].unique().tolist()
        for u, v in combinations(sorted(nodes), 2):
            if G.has_edge(u, v):
                G[u][v]["weight"] += 1
                if rec_id not in G[u][v]["records"]:
                    G[u][v]["records"].append(rec_id)
                G[u][v]["dates"].append(date_val)
            else:
                G.add_edge(u, v, weight=1, records=[rec_id], dates=[date_val])
    return G

def compute_analytics(G: nx.Graph) -> pd.DataFrame:
    if G.number_of_nodes() == 0:
        return pd.DataFrame()
    deg = nx.degree_centrality(G)
    bet = nx.betweenness_centrality(G)
    rows = []
    for node, data in G.nodes(data=True):
        rows.append({
            "Entity": node,
            "Category": data.get("entity_type", "Unknown"),
            "Connections": G.degree(node),
            "Degree Centrality": round(deg[node], 3),
            "Bridge Score (Betweenness)": round(bet[node], 3),
            "Source FIRs": ", ".join(data.get("records", []))
        })
    return pd.DataFrame(rows).sort_values(by=["Connections", "Bridge Score (Betweenness)"], ascending=False)

def render_pyvis_html(G: nx.Graph) -> str:
    net = Network(height="520px", width="100%", bgcolor="#050B18", font_color="#F8FAFC")
    net.barnes_hut(gravity=-3500, central_gravity=0.35, spring_length=140)

    for node, data in G.nodes(data=True):
        etype = data.get("entity_type", "Person")
        color = TYPE_COLORS.get(etype, "#38BDF8")
        recs = ", ".join(data.get("records", []))
        title_html = f"<b>{node}</b><br>Type: {etype}<br>FIRs: {recs}"
        net.add_node(
            node,
            label=node,
            title=title_html,
            color={"background": color, "border": "#FFFFFF", "highlight": {"background": "#FDE047", "border": "#FFFFFF"}},
            size=18 + (G.degree(node) * 4),
            font={"size": 14, "face": "Inter, sans-serif"}
        )

    for u, v, data in G.edges(data=True):
        recs = ", ".join(data.get("records", []))
        net.add_edge(
            u, v,
            value=data.get("weight", 1),
            title=f"Linked in: {recs}",
            color={"color": "rgba(56, 189, 248, 0.55)", "highlight": "#F59E0B"}
        )

    return net.generate_html()