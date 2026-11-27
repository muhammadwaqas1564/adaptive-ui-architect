import { useEffect, useState } from "react";

export function Pricing() {
  const [plans, setPlans] = useState([]);
  useEffect(() => {
    fetch("/api/plans").then((r) => r.json()).then(setPlans);
  }, []);
  return (
    <section className="bg-gradient-to-r from-purple-500 to-pink-500 w-screen">
      <h2 className="bg-clip-text text-transparent">Unlock The Full Potential Today</h2>
      <div onClick={() => setPlans([])} className="bg-[#3B82F6] p-4">Reset</div>
      <button className="h-4 w-4" aria-label="Close" onClick={() => alert("Saved!")}>x</button>
      <span tabIndex={3}>Focusable span</span>
      {plans.map((p) => <PlanCard key={p.id} plan={p} />)}
      <form onSubmit={(e) => e.preventDefault()}><input placeholder="Coupon" /></form>
      <p style={{ color: "#ff0044" }}>Limited offer</p>
    </section>
  );
}
