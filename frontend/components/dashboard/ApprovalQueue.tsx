"use client";

import { useState } from "react";
import { ReroutePlan } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from "@/components/ui/dialog";
import { Separator } from "@/components/ui/separator";
import { Loader2, Check, X, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

interface ApprovalQueueProps {
  plans: ReroutePlan[];
  onUpdate: () => void;
}

export function ApprovalQueue({ plans, onUpdate }: ApprovalQueueProps) {
  const [selectedPlan, setSelectedPlan] = useState<ReroutePlan | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);

  const handleDecision = async (plan: ReroutePlan, decision: "approved" | "rejected") => {
    setIsProcessing(true);
    try {
      await api.plans.approve(plan.id, decision, "operator");
      toast.success(`Reroute ${decision}`);
      onUpdate();
      setSelectedPlan(null);
    } catch (error) {
      toast.error(`Failed to ${decision} reroute: ${error instanceof Error ? error.message : "Unknown error"}`);
    } finally {
      setIsProcessing(false);
    }
  };

  const getSeverityColor = (costUplift: number) => {
    if (costUplift > 20) return "destructive";
    if (costUplift > 15) return "warning";
    return "secondary";
  };

  if (plans.length === 0) {
    return (
      <Card className="h-full">
        <CardHeader>
          <CardTitle>Approval Queue</CardTitle>
        </CardHeader>
        <CardContent className="flex items-center justify-center h-[300px] text-muted-foreground">
          No pending approvals
        </CardContent>
      </Card>
    );
  }

  return (
    <>
      <Card className="h-full">
        <CardHeader>
          <CardTitle>Approval Queue ({plans.length})</CardTitle>
        </CardHeader>
        <CardContent>
          <ScrollArea className="h-[400px]">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Shipment</TableHead>
                  <TableHead>Cost Impact</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {plans.map((plan) => (
                  <TableRow key={plan.id}>
                    <TableCell>
                      <div>
                        <div className="font-medium">{plan.shipment_details.tracking_id}</div>
                        <div className="text-xs text-muted-foreground">
                          {plan.shipment_details.carrier}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={
                          plan.cost_uplift_pct > 20
                            ? "destructive"
                            : plan.cost_uplift_pct > 15
                            ? "warning"
                            : "secondary"
                        }
                      >
                        +{plan.cost_uplift_pct.toFixed(1)}%
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setSelectedPlan(plan)}
                        >
                          View
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </ScrollArea>
        </CardContent>
      </Card>

      <Dialog open={!!selectedPlan} onOpenChange={() => setSelectedPlan(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Reroute Plan Details</DialogTitle>
            <DialogDescription>
              Review the proposed reroute before making a decision
            </DialogDescription>
          </DialogHeader>

          {selectedPlan && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-sm text-muted-foreground">Shipment</div>
                  <div className="font-medium">{selectedPlan.shipment_details.tracking_id}</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Carrier</div>
                  <div className="font-medium">{selectedPlan.shipment_details.carrier}</div>
                </div>
              </div>

              <Separator />

              <div>
                <div className="flex items-center gap-2 mb-2">
                  <AlertTriangle className="h-4 w-4" />
                  <span className="font-medium">Cost Impact</span>
                </div>
                <Badge
                  variant={
                    selectedPlan.cost_uplift_pct > 20
                      ? "destructive"
                      : selectedPlan.cost_uplift_pct > 15
                      ? "warning"
                      : "secondary"
                  }
                  className="text-lg px-3 py-1"
                >
                  +{selectedPlan.cost_uplift_pct.toFixed(1)}%
                </Badge>
              </div>

              <div>
                <div className="text-sm text-muted-foreground mb-1">Reason</div>
                <div className="text-sm">{selectedPlan.reason}</div>
              </div>

              <div>
                <div className="text-sm text-muted-foreground mb-1">Original Route</div>
                <div className="text-xs text-muted-foreground">
                  {selectedPlan.original_lanes.length} lanes
                </div>
              </div>

              <div>
                <div className="text-sm text-muted-foreground mb-1">Proposed Route</div>
                <div className="text-xs text-muted-foreground">
                  {selectedPlan.new_lanes.length} lanes
                </div>
              </div>
            </div>
          )}

          <DialogFooter className="gap-2 sm:justify-end">
            <Button
              variant="outline"
              onClick={() => selectedPlan && handleDecision(selectedPlan, "rejected")}
              disabled={isProcessing}
            >
              {isProcessing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <X className="h-4 w-4" />
              )}
              <span className="ml-2">Reject</span>
            </Button>
            <Button
              variant="default"
              onClick={() => selectedPlan && handleDecision(selectedPlan, "approved")}
              disabled={isProcessing}
            >
              {isProcessing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Check className="h-4 w-4" />
              )}
              <span className="ml-2">Approve</span>
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
