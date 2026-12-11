"use client";

import { useMemo, useState } from "react";
import { Elements, PaymentElement, useElements, useStripe } from "@stripe/react-stripe-js";
import { loadStripe, type Stripe } from "@stripe/stripe-js";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";

const stripeCache = new Map<string, Promise<Stripe | null>>();

function stripeFor(publishableKey: string): Promise<Stripe | null> {
  if (!stripeCache.has(publishableKey)) {
    stripeCache.set(publishableKey, loadStripe(publishableKey));
  }
  return stripeCache.get(publishableKey) as Promise<Stripe | null>;
}

type CardPaymentFormProps = {
  publishableKey: string;
  clientSecret: string;
  onConfirmed: () => void;
};

/** Stripe Payment Element for Winlib card payments (USD). */
export function CardPaymentForm({
  publishableKey,
  clientSecret,
  onConfirmed,
}: CardPaymentFormProps) {
  const stripePromise = useMemo(() => stripeFor(publishableKey), [publishableKey]);
  return (
    <Elements
      stripe={stripePromise}
      options={{
        clientSecret,
        appearance: { theme: "stripe", variables: { borderRadius: "10px" } },
      }}
    >
      <CardForm onConfirmed={onConfirmed} />
    </Elements>
  );
}

function CardForm({ onConfirmed }: { onConfirmed: () => void }) {
  const stripe = useStripe();
  const elements = useElements();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function pay() {
    if (!stripe || !elements) return;
    setSubmitting(true);
    setError(null);
    const result = await stripe.confirmPayment({
      elements,
      redirect: "if_required",
    });
    setSubmitting(false);
    if (result.error) {
      setError(result.error.message ?? "Card payment failed. Check the details and try again.");
      return;
    }
    onConfirmed();
  }

  return (
    <div className="space-y-3">
      <PaymentElement />
      {error ? (
        <p className="text-destructive text-sm" role="alert">
          {error}
        </p>
      ) : null}
      <Button
        type="button"
        className="w-full"
        disabled={!stripe || submitting}
        onClick={() => void pay()}
      >
        {submitting ? (
          <>
            <Loader2 className="animate-spin" aria-hidden />
            Confirming card…
          </>
        ) : (
          "Pay securely"
        )}
      </Button>
      <p className="text-muted-foreground text-center text-[11px]">
        Card details are entered on a secure Stripe form and are never stored by Novixa.
      </p>
    </div>
  );
}
