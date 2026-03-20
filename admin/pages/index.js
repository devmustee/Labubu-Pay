export default function Home() {
  const cards = [
    { title: "Users", value: "1,204", hint: "Phone-linked accounts" },
    { title: "24h Volume", value: "NGN 42.1M", hint: "Crypto and fiat turnover" },
    { title: "Pending Claims", value: "37", hint: "Unregistered recipients" },
    { title: "Withdrawals", value: "12 Processing", hint: "Bank payout queue" },
  ];

  return (
    <main style={{ fontFamily: "Inter, sans-serif", padding: 24, background: "#0a1020", minHeight: "100vh" }}>
      <h1 style={{ color: "white", marginBottom: 20 }}>Labubu Pay Admin</h1>
      <div style={{ display: "grid", gap: 14, gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))" }}>
        {cards.map((card) => (
          <div key={card.title} style={{ background: "#111a31", border: "1px solid #223058", borderRadius: 12, padding: 16 }}>
            <div style={{ color: "#8fa1ca", fontSize: 13 }}>{card.title}</div>
            <div style={{ color: "white", fontWeight: 700, fontSize: 24 }}>{card.value}</div>
            <div style={{ color: "#9aa8c8", fontSize: 12 }}>{card.hint}</div>
          </div>
        ))}
      </div>
    </main>
  );
}
