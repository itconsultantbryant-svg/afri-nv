import { cn } from "@/lib/utils/cn";

type AuthCardProps = {
  children: React.ReactNode;
  className?: string;
};

export function AuthCard({ children, className }: AuthCardProps) {
  return (
    <div
      className={cn(
        "border-border/80 bg-card/95 mx-auto w-full max-w-md rounded-2xl border p-6 shadow-sm backdrop-blur sm:p-8",
        className,
      )}
    >
      {children}
    </div>
  );
}
