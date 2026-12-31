"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import type {
  AttachCardInput,
  CheckoutInput,
  CouponInput,
  CreateManualPaymentInput,
  InitiateOnlinePaymentInput,
} from "@/features/billing/types";
import {
  applyCoupon,
  attachCard,
  createCheckout,
  createManualPayment,
  fetchInvoices,
  fetchManualPaymentInstructions,
  fetchManualPayments,
  fetchOnlinePaymentStatus,
  fetchPlans,
  fetchSubscription,
  fetchTokenUsageLimits,
  fetchUsage,
  initiateOnlinePayment,
  cancelSubscription,
  reactivateSubscription,
  redeemCoupon,
  startTrial,
  updatePaymentMethod,
  updateDailyTokenLimit,
} from "@/features/billing/api/billing-api";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useOrganizationsStore } from "@/features/organizations/stores/organizations-store";
import { getErrorMessage } from "@/lib/api/errors";

export const billingKeys = {
  all: ["billing"] as const,
  plans: (orgId: string | null) => [...billingKeys.all, "plans", orgId] as const,
  subscription: (orgId: string | null) => [...billingKeys.all, "subscription", orgId] as const,
  invoices: (orgId: string | null) => [...billingKeys.all, "invoices", orgId] as const,
  usage: (orgId: string | null) => [...billingKeys.all, "usage", orgId] as const,
  manualInstructions: () => [...billingKeys.all, "manual-instructions"] as const,
  manualPayments: (orgId: string | null) => [...billingKeys.all, "manual-payments", orgId] as const,
  onlinePayment: (intentId: string | null) =>
    [...billingKeys.all, "online-payment", intentId] as const,
  usageLimits: (orgId: string | null) => [...billingKeys.all, "usage-limits", orgId] as const,
};

export function useOrgId() {
  const storeId = useOrganizationsStore((s) => s.activeOrganizationId);
  const authOrgId = useAuthStore((s) => s.organization?.id ?? null);
  return storeId ?? authOrgId;
}

export function usePlans() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.plans(orgId),
    queryFn: () => fetchPlans(orgId),
    enabled: Boolean(orgId),
  });
}

export function useSubscription() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.subscription(orgId),
    queryFn: () => fetchSubscription(orgId),
    enabled: Boolean(orgId),
  });
}

export function useInvoices() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.invoices(orgId),
    queryFn: () => fetchInvoices(orgId),
    enabled: Boolean(orgId),
  });
}

export function useUsageMeters() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.usage(orgId),
    queryFn: () => fetchUsage(orgId),
    enabled: Boolean(orgId),
  });
}

export function useCheckout() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CheckoutInput) => createCheckout(input, orgId),
    onSuccess: (result) => {
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
      void queryClient.invalidateQueries({ queryKey: billingKeys.plans(orgId) });
      if (result.url) {
        window.location.href = result.url;
        return;
      }
      toast.success("Trial started — add a card before it ends to keep auto-renewal on");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useStartTrial() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (planCode: string) => startTrial(planCode, orgId),
    onSuccess: (result) => {
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
      void queryClient.invalidateQueries({ queryKey: billingKeys.plans(orgId) });
      toast.success(`Your ${result.planCode ?? "plan"} trial is active`);
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useApplyCoupon() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CouponInput) => applyCoupon(input, orgId),
    onSuccess: (result) => {
      toast.success(result.message);
      void queryClient.invalidateQueries({
        queryKey: billingKeys.subscription(orgId),
      });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useManualPaymentInstructions() {
  return useQuery({
    queryKey: billingKeys.manualInstructions(),
    queryFn: fetchManualPaymentInstructions,
  });
}

export function useManualPayments(pollForApproval = false) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.manualPayments(orgId),
    queryFn: () => fetchManualPayments(orgId),
    enabled: Boolean(orgId),
    refetchInterval: pollForApproval ? 5000 : false,
  });
}

export function useCreateManualPayment() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CreateManualPaymentInput) => createManualPayment(input, orgId),
    onSuccess: () => {
      toast.success("Payment submitted for admin approval");
      void queryClient.invalidateQueries({ queryKey: billingKeys.manualPayments(orgId) });
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useAttachCard() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: AttachCardInput) => attachCard(input, orgId),
    onSuccess: () => {
      toast.success("Card saved — trial will auto-charge when it ends");
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdatePaymentMethod() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: AttachCardInput) => updatePaymentMethod(input, orgId),
    onSuccess: () => {
      toast.success("Payment method updated — automatic renewal is on");
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCancelSubscription() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => cancelSubscription(orgId),
    onSuccess: (result) => {
      toast.success(
        result.effectiveAt
          ? `Subscription will cancel on ${result.effectiveAt.slice(0, 10)}`
          : "Subscription scheduled to cancel at period end",
      );
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useReactivateSubscription() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => reactivateSubscription(orgId),
    onSuccess: () => {
      toast.success("Cancellation undone — subscription remains active");
      void queryClient.invalidateQueries({ queryKey: billingKeys.subscription(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useInitiateOnlinePayment() {
  const orgId = useOrgId();
  return useMutation({
    mutationFn: (input: InitiateOnlinePaymentInput) => initiateOnlinePayment(input, orgId),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useOnlinePaymentStatus(intentId: string | null) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.onlinePayment(intentId),
    queryFn: () => fetchOnlinePaymentStatus(intentId as string, orgId),
    enabled: Boolean(intentId && orgId),
    refetchInterval: (query) => {
      const payment = query.state.data;
      if (!payment) return 4000;
      if (["succeeded", "failed", "cancelled"].includes(payment.status)) return false;
      // An unconfirmed provider outcome with a failure code will not resolve
      // by waiting; stop polling and let the user retry.
      if (payment.status === "unknown" && payment.failureCode) return false;
      return 4000;
    },
    refetchIntervalInBackground: false,
  });
}

export function useTokenUsageLimits() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: billingKeys.usageLimits(orgId),
    queryFn: () => fetchTokenUsageLimits(orgId),
    enabled: Boolean(orgId),
    refetchInterval: 15_000,
  });
}

export function useUpdateDailyTokenLimit() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (dailyLimit: number) => updateDailyTokenLimit(dailyLimit, orgId),
    onSuccess: (data) => {
      queryClient.setQueryData(billingKeys.usageLimits(orgId), data);
      toast.success("Daily AI limit updated");
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useRedeemCoupon() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ code, planCode }: { code: string; planCode: string }) =>
      redeemCoupon(code, planCode, orgId),
    onSuccess: (result) => {
      toast.success(result.message || "Coupon applied");
      void queryClient.invalidateQueries({ queryKey: billingKeys.all });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
