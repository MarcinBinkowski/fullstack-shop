import { useState } from "react";
import { toast } from "sonner";
import { useCheckoutOrdersCancelCreate } from "@/api/generated/shop/checkout/checkout";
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

interface CancelOrderDialogProps {
  orderId: number;
  orderNumber: string;
  onSettled: () => unknown;
}

export function CancelOrderDialog({
  orderId,
  orderNumber,
  onSettled,
}: CancelOrderDialogProps) {
  const [open, setOpen] = useState(false);
  const cancelMutation = useCheckoutOrdersCancelCreate({
    mutation: {
      onSuccess: () => toast.success(`Order ${orderNumber} was cancelled`),
      onSettled: () => {
        setOpen(false);
        void onSettled();
      },
    },
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="destructive">Cancel order</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Cancel order {orderNumber}?</DialogTitle>
          <DialogDescription>
            The items return to stock and the customer gets a full refund. This cannot
            be undone.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => setOpen(false)}
            disabled={cancelMutation.isPending}
          >
            Keep order
          </Button>
          <Button
            variant="destructive"
            onClick={() => cancelMutation.mutate({ id: orderId })}
            disabled={cancelMutation.isPending}
          >
            Cancel and refund
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
