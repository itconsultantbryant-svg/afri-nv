"use client";

import { useEffect, useState } from "react";
import { Loader2, Smartphone } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useRequestPhoneOtp, useVerifyPhoneOtp } from "@/features/auth/hooks/use-auth";
import { getErrorMessage } from "@/lib/api/errors";

export function PhoneOtpDialog() {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<"phone" | "code">("phone");
  const [phone, setPhone] = useState("");
  const [fullName, setFullName] = useState("");
  const [code, setCode] = useState("");
  const [maskedPhone, setMaskedPhone] = useState("");
  const [resendIn, setResendIn] = useState(0);
  const request = useRequestPhoneOtp();
  const verify = useVerifyPhoneOtp();

  useEffect(() => {
    if (resendIn <= 0) return;
    const timer = window.setTimeout(() => setResendIn((value) => value - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [resendIn]);

  function reset() {
    setStep("phone");
    setCode("");
    setMaskedPhone("");
    setResendIn(0);
  }

  function sendCode() {
    request.mutate(
      { phone: phone.trim(), fullName: fullName.trim() },
      {
        onSuccess: (data) => {
          setMaskedPhone(data.phone || phone.trim());
          setStep("code");
          setResendIn(60);
        },
      },
    );
  }

  function submitCode() {
    verify.mutate(
      { phone: phone.trim(), code: code.trim() },
      {
        onSuccess: () => {
          setOpen(false);
          reset();
        },
      },
    );
  }

  const error = request.error ?? verify.error;

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) {
          reset();
          request.reset();
          verify.reset();
        }
      }}
    >
      <DialogTrigger asChild>
        <Button type="button" variant="outline" className="w-full">
          <Smartphone className="h-4 w-4" aria-hidden />
          Continue with phone
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>
            {step === "phone" ? "Sign in with your phone" : "Enter your code"}
          </DialogTitle>
          <DialogDescription>
            {step === "phone"
              ? "We text a 6-digit code from Novixa AI. New numbers get an account automatically."
              : `Enter the code we sent to ${maskedPhone}.`}
          </DialogDescription>
        </DialogHeader>

        {step === "phone" ? (
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label htmlFor="otp-phone">Phone number</Label>
              <Input
                id="otp-phone"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                placeholder="0775551234"
                inputMode="tel"
                autoComplete="tel"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="otp-name">Your name (optional)</Label>
              <Input
                id="otp-name"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                placeholder="Used when we create your account"
                autoComplete="name"
              />
            </div>
          </div>
        ) : (
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label htmlFor="otp-code">6-digit code</Label>
              <Input
                id="otp-code"
                value={code}
                onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 6))}
                placeholder="123456"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && code.trim().length >= 4) submitCode();
                }}
              />
            </div>
            <div className="flex items-center justify-between gap-3 text-xs">
              <button
                type="button"
                className="text-muted-foreground hover:text-foreground underline underline-offset-4"
                onClick={reset}
              >
                Use a different number
              </button>
              <button
                type="button"
                className="text-primary disabled:text-muted-foreground font-medium underline-offset-4 hover:underline disabled:no-underline"
                disabled={resendIn > 0 || request.isPending}
                onClick={sendCode}
              >
                {resendIn > 0 ? `Resend in ${resendIn}s` : "Resend code"}
              </button>
            </div>
          </div>
        )}

        {error ? (
          <p className="text-destructive text-sm" role="alert">
            {getErrorMessage(error)}
          </p>
        ) : null}

        <DialogFooter>
          {step === "phone" ? (
            <Button
              type="button"
              className="w-full"
              disabled={!phone.trim() || request.isPending}
              onClick={sendCode}
            >
              {request.isPending ? (
                <>
                  <Loader2 className="animate-spin" aria-hidden />
                  Sending…
                </>
              ) : (
                "Send code"
              )}
            </Button>
          ) : (
            <Button
              type="button"
              className="w-full"
              disabled={code.trim().length < 4 || verify.isPending}
              onClick={submitCode}
            >
              {verify.isPending ? (
                <>
                  <Loader2 className="animate-spin" aria-hidden />
                  Verifying…
                </>
              ) : (
                "Verify and continue"
              )}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
