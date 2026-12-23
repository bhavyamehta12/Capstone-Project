// Adapted from shadcn/ui Button (MIT).
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import { cn } from "@/lib/utils";
const variants = cva(
  "inline-flex items-center justify-center gap-2 font-semibold rounded-lg px-4 py-2 text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed min-h-10",
  {
    variants: {
      variant: {
        primary: "bg-primary text-white hover:bg-indigo-800 shadow-sm",
        secondary: "bg-white border border-slate-300 hover:bg-slate-50",
        ghost: "text-primary hover:bg-indigo-50",
        danger: "bg-red-700 text-white hover:bg-red-800",
      },
    },
    defaultVariants: { variant: "primary" },
  },
);
export function Button({ asChild, variant, className, ...props }) {
  const Tag = asChild ? Slot : "button";
  return <Tag className={cn(variants({ variant }), className)} {...props} />;
}
