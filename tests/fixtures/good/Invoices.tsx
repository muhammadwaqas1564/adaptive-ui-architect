import { useQuery } from "@tanstack/react-query";

export function Invoices() {
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: ["invoices"], queryFn: () => fetch("/api/invoices").then((r) => r.json()) });
  if (isLoading) return <InvoiceSkeleton />;
  if (isError) return <p role="alert">Couldn't load invoices. <button type="button" onClick={() => refetch()}>Try again</button></p>;
  if (data.length === 0) return <EmptyState title="No invoices yet" action="Create your first invoice" />;
  return (
    <section className="bg-surface text-text">
      <h2 className="font-display">Recent invoices</h2>
      <ul>{data.map((inv) => <li key={inv.id}><a href={`/invoices/${inv.id}`}>{inv.number}</a></li>)}</ul>
      <button type="button" className="size-11 rounded-md" aria-label="Filter invoices"><FilterIcon aria-hidden="true" /></button>
    </section>
  );
}
