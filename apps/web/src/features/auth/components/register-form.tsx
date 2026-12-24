"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PasswordInput } from "@/components/ui/password-input";
import { SocialButtons } from "@/features/auth/components/social-buttons";
import { useRegister } from "@/features/auth/hooks/use-auth";
import { getErrorMessage } from "@/lib/api/errors";
import { registerSchema, type RegisterInput } from "@/lib/validations/auth";
import type { PublicPlan } from "@/config/plans";
import { ROUTES } from "@/lib/constants";

type RegisterFormProps = {
  plan?: PublicPlan;
  next?: string;
};

export function RegisterForm({ plan, next }: RegisterFormProps) {
  const registerMutation = useRegister({ next });
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterInput>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      fullName: "",
      email: "",
      organizationName: "",
      planCode: plan?.code ?? "",
      password: "",
      confirmPassword: "",
    },
  });

  function onSubmit(values: RegisterInput) {
    registerMutation.mutate({
      fullName: values.fullName,
      email: values.email,
      organizationName: values.organizationName || undefined,
      planCode: plan?.code ?? (values.planCode || undefined),
      password: values.password,
    });
  }

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="space-y-4"
      noValidate
      aria-label="Create account"
    >
      <div className="space-y-2">
        <Label htmlFor="fullName">Full name</Label>
        <Input
          id="fullName"
          autoComplete="name"
          placeholder="Alex Morgan"
          aria-invalid={!!errors.fullName}
          aria-describedby={errors.fullName ? "fullName-error" : undefined}
          {...register("fullName")}
        />
        {errors.fullName ? (
          <p id="fullName-error" className="text-destructive text-sm" role="alert">
            {errors.fullName.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="email">Work email</Label>
        <Input
          id="email"
          type="email"
          autoComplete="email"
          placeholder="you@company.com"
          aria-invalid={!!errors.email}
          aria-describedby={errors.email ? "email-error" : undefined}
          {...register("email")}
        />
        {errors.email ? (
          <p id="email-error" className="text-destructive text-sm" role="alert">
            {errors.email.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="organizationName">
          Organization <span className="text-muted-foreground font-normal">(optional)</span>
        </Label>
        <Input
          id="organizationName"
          autoComplete="organization"
          placeholder="Acme Inc."
          aria-invalid={!!errors.organizationName}
          aria-describedby={
            errors.organizationName ? "organizationName-error" : "organizationName-help"
          }
          {...register("organizationName")}
        />
        <p id="organizationName-help" className="text-muted-foreground text-xs">
          Leave blank and we will create a personal workspace you can rename later.
        </p>
        {errors.organizationName ? (
          <p id="organizationName-error" className="text-destructive text-sm" role="alert">
            {errors.organizationName.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="password">Password</Label>
        <PasswordInput
          id="password"
          autoComplete="new-password"
          placeholder="••••••••"
          aria-invalid={!!errors.password}
          aria-describedby={errors.password ? "password-error" : undefined}
          {...register("password")}
        />
        {errors.password ? (
          <p id="password-error" className="text-destructive text-sm" role="alert">
            {errors.password.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="confirmPassword">Confirm password</Label>
        <PasswordInput
          id="confirmPassword"
          autoComplete="new-password"
          placeholder="••••••••"
          aria-invalid={!!errors.confirmPassword}
          aria-describedby={errors.confirmPassword ? "confirmPassword-error" : undefined}
          {...register("confirmPassword")}
        />
        {errors.confirmPassword ? (
          <p id="confirmPassword-error" className="text-destructive text-sm" role="alert">
            {errors.confirmPassword.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className="w-full" disabled={registerMutation.isPending}>
        {registerMutation.isPending ? (
          <>
            <Loader2 className="animate-spin" aria-hidden />
            Creating account…
          </>
        ) : plan ? (
          `Create account · ${plan.name}`
        ) : (
          "Create account"
        )}
      </Button>

      {registerMutation.isError ? (
        <p
          className="border-destructive/30 bg-destructive/5 text-destructive rounded-lg border px-3 py-2 text-sm"
          role="alert"
        >
          {getErrorMessage(registerMutation.error)}
        </p>
      ) : null}

      <SocialButtons />

      <p className="text-muted-foreground text-center text-xs leading-relaxed">
        {plan ? (
          <>
            You are starting on <strong className="text-foreground">{plan.name}</strong>. Your trial
            terms are confirmed before any charge.
          </>
        ) : (
          <>Choose a plan during onboarding. Your trial terms are confirmed before any charge.</>
        )}
      </p>

      <p className="text-muted-foreground text-center text-sm">
        Already have an account?{" "}
        <Link
          href={next ? `${ROUTES.login}?next=${encodeURIComponent(next)}` : ROUTES.login}
          className="text-primary focus-visible:ring-ring font-medium underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2"
        >
          Sign in
        </Link>
      </p>
    </form>
  );
}
