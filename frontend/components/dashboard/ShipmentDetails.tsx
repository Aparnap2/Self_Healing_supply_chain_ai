"use client";

import { Shipment, Lane, AuditLog } from "@/lib/api";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from "@/components/ui/sheet";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Separator } from "@/components/ui/separator";
import { Card, CardContent } from "@/components/ui/card";

interface ShipmentDetailsProps {
  shipment: Shipment | null;
  lanes: Lane[];
  auditLogs: AuditLog[];
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ShipmentDetails({
  shipment,
  lanes,
  auditLogs,
  open,
  onOpenChange,
}: ShipmentDetailsProps) {
  if (!shipment) return null;

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "delayed":
        return <Badge variant="destructive">{status}</Badge>;
      case "rerouted":
        return <Badge variant="warning">{status}</Badge>;
      case "in_transit":
        return <Badge variant="default">{status.replace("_", " ")}</Badge>;
      default:
        return <Badge variant="secondary">{status}</Badge>;
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[400px] sm:w-[540px]">
        <SheetHeader>
          <SheetTitle>Shipment Details</SheetTitle>
          <SheetDescription>
            View shipment information and audit trail
          </SheetDescription>
        </SheetHeader>

        <Tabs defaultValue="details" className="mt-4">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="details">Details</TabsTrigger>
            <TabsTrigger value="route">Route</TabsTrigger>
            <TabsTrigger value="history">History</TabsTrigger>
          </TabsList>

          <TabsContent value="details" className="mt-4">
            <Card>
              <CardContent className="pt-4 space-y-4">
                <div className="flex justify-between items-center">
                  <div>
                    <div className="text-sm text-muted-foreground">Tracking ID</div>
                    <div className="font-mono font-bold">{shipment.tracking_id}</div>
                  </div>
                  {getStatusBadge(shipment.status)}
                </div>

                <Separator />

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <div className="text-sm text-muted-foreground">Carrier</div>
                    <div className="font-medium">{shipment.carrier || "N/A"}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">Cargo Type</div>
                    <div className="font-medium capitalize">{shipment.cargo_type}</div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <div className="text-sm text-muted-foreground">Priority</div>
                    <div className="font-medium">{shipment.priority}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">SLA Deadline</div>
                    <div className="font-medium">
                      {new Date(shipment.sla_deadline).toLocaleString()}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="route" className="mt-4">
            <ScrollArea className="h-[300px]">
              <div className="space-y-2">
                {lanes.length === 0 ? (
                  <div className="text-center text-muted-foreground py-8">
                    No route data available
                  </div>
                ) : (
                  lanes.map((lane, index) => (
                    <Card key={lane.id}>
                      <CardContent className="pt-4">
                        <div className="flex items-center gap-2">
                          <Badge variant="outline">{index + 1}</Badge>
                          <span className="font-medium">
                            {lane.origin_details.city}
                          </span>
                          <span className="text-muted-foreground">→</span>
                          <span className="font-medium">
                            {lane.destination_details.city}
                          </span>
                        </div>
                        <div className="mt-2 text-sm text-muted-foreground">
                          <div>Transit: {lane.base_transit_hours}h</div>
                          <div>Cost: ${lane.base_cost}</div>
                        </div>
                      </CardContent>
                    </Card>
                  ))
                )}
              </div>
            </ScrollArea>
          </TabsContent>

          <TabsContent value="history" className="mt-4">
            <ScrollArea className="h-[300px]">
              <Accordion type="single" collapsible className="w-full">
                {auditLogs.length === 0 ? (
                  <div className="text-center text-muted-foreground py-8">
                    No audit history available
                  </div>
                ) : (
                  auditLogs.map((log) => (
                    <AccordionItem key={log.id} value={log.id}>
                      <AccordionTrigger className="hover:no-underline">
                        <div className="flex items-center gap-2 text-sm">
                          <Badge variant="outline" className="text-xs">
                            {log.action}
                          </Badge>
                          <span className="text-muted-foreground">
                            {new Date(log.timestamp).toLocaleString()}
                          </span>
                        </div>
                      </AccordionTrigger>
                      <AccordionContent>
                        <div className="text-sm space-y-2">
                          <div>
                            <span className="font-medium">Actor: </span>
                            {log.actor}
                          </div>
                          {log.message && (
                            <div className="text-muted-foreground">
                              {log.message}
                            </div>
                          )}
                          {Object.keys(log.payload).length > 0 && (
                            <pre className="text-xs bg-muted p-2 rounded mt-2 overflow-x-auto">
                              {JSON.stringify(log.payload, null, 2)}
                            </pre>
                          )}
                        </div>
                      </AccordionContent>
                    </AccordionItem>
                  ))
                )}
              </Accordion>
            </ScrollArea>
          </TabsContent>
        </Tabs>
      </SheetContent>
    </Sheet>
  );
}
