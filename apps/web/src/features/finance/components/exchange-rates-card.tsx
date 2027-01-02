"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useCreateExchangeRate, useExchangeRates } from "@/features/finance/hooks/use-finance";

export function ExchangeRatesCard() {
  const { data: rates, isLoading, isError } = useExchangeRates();
  const createRate = useCreateExchangeRate();
  const [form, setForm] = useState({
    base_currency: "USD",
    quote_currency: "LRD",
    rate: "",
    effective_date: new Date().toISOString().slice(0, 10),
    notes: "",
  });

  const submit = () => {
    createRate.mutate(
      {
        ...form,
        base_currency: form.base_currency.trim().toUpperCase(),
        quote_currency: form.quote_currency.trim().toUpperCase(),
        rate: form.rate.trim(),
        notes: form.notes.trim() || undefined,
      },
      { onSuccess: () => setForm((prev) => ({ ...prev, rate: "", notes: "" })) },
    );
  };

  return (
    <div className="border-border bg-card rounded-xl border p-5">
      <h2 className="font-display text-lg font-semibold">FX rates (manual assumptions)</h2>
      <p className="text-muted-foreground mt-1 text-sm">
        Used for multi-currency reporting conversions. Only rates you enter are applied — missing
        rates are reported as unavailable, never estimated.
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Input
          aria-label="Base currency"
          value={form.base_currency}
          onChange={(e) => setForm({ ...form, base_currency: e.target.value })}
          placeholder="Base"
          className="w-24 uppercase"
          maxLength={8}
        />
        <Input
          aria-label="Quote currency"
          value={form.quote_currency}
          onChange={(e) => setForm({ ...form, quote_currency: e.target.value })}
          placeholder="Quote"
          className="w-24 uppercase"
          maxLength={8}
        />
        <Input
          aria-label="Rate"
          value={form.rate}
          onChange={(e) => setForm({ ...form, rate: e.target.value })}
          placeholder="Rate"
          className="w-32"
          inputMode="decimal"
        />
        <Input
          aria-label="Effective date"
          type="date"
          value={form.effective_date}
          onChange={(e) => setForm({ ...form, effective_date: e.target.value })}
          className="w-40"
        />
        <Input
          aria-label="Notes"
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
          placeholder="Notes (optional)"
          className="min-w-[160px] flex-1"
          maxLength={255}
        />
        <Button
          type="button"
          size="sm"
          disabled={
            createRate.isPending ||
            !form.rate.trim() ||
            !form.base_currency.trim() ||
            !form.quote_currency.trim()
          }
          onClick={submit}
        >
          {createRate.isPending ? "Saving…" : "Save rate"}
        </Button>
      </div>

      <div className="divide-border mt-4 divide-y rounded-lg border">
        {isLoading ? (
          <p className="text-muted-foreground p-3 text-sm">Loading exchange rates…</p>
        ) : isError ? (
          <p className="text-muted-foreground p-3 text-sm">Could not load exchange rates.</p>
        ) : !rates || rates.length === 0 ? (
          <p className="text-muted-foreground p-3 text-sm">No manual FX rates configured.</p>
        ) : (
          rates.slice(0, 10).map((item) => (
            <div
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-sm"
            >
              <span className="font-medium">
                {item.quote_currency} → {item.base_currency}
              </span>
              <span className="text-muted-foreground text-xs">
                {item.rate} · effective {item.effective_date} · {item.source}
                {item.notes ? ` · ${item.notes}` : ""}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
