"use client";

import type { CarrierQuote, QuoteComparison } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { CheckCircle2, Clock, DollarSign, Truck, Star, TrendingUp } from "lucide-react";

interface QuoteComparisonProps {
  comparison: QuoteComparison;
  onSelect?: (quoteId: string) => void;
  isLoading?: boolean;
}

export function QuoteComparison({ comparison, onSelect, isLoading }: QuoteComparisonProps) {
  const { quotes, recommended_id, urgency_score } = comparison;

  if (quotes.length === 0) {
    return null;
  }

  const getCarrierIcon = (carrierType: string) => {
    switch (carrierType) {
      case "express":
        return <Clock className="w-4 h-4" />;
      case "freight":
        return <Truck className="w-4 h-4" />;
      default:
        return <Truck className="w-4 h-4" />;
    }
  };

  const getTypeBadgeVariant = (type: string) => {
    switch (type) {
      case "express":
        return "default";
      case "freight":
        return "secondary";
      default:
        return "outline";
    }
  };

  const formatCurrency = (price: number, currency: string = "USD") => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(price);
  };

  const getUrgencyLabel = (score: number) => {
    if (score > 80) return { label: "Critical", color: "text-red-500" };
    if (score > 50) return { label: "High", color: "text-orange-500" };
    if (score > 25) return { label: "Medium", color: "text-yellow-500" };
    return { label: "Low", color: "text-green-500" };
  };

  const urgency = getUrgencyLabel(urgency_score);

  return (
    <Card className="mt-4">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-muted-foreground" />
            Carrier Quotes
          </CardTitle>
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm text-muted-foreground">
              Urgency: <span className={urgency.color}>{urgency.label}</span> ({urgency_score})
            </span>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {quotes.map((quote) => {
            const isRecommended = quote.id === recommended_id;
            const isSelected = quote.status === "selected";

            return (
              <div
                key={quote.id}
                className={`relative rounded-lg border-2 p-4 transition-all ${
                  isRecommended
                    ? "border-green-500 bg-green-50 dark:bg-green-950/20"
                    : isSelected
                    ? "border-blue-500 bg-blue-50 dark:bg-blue-950/20"
                    : "border-border"
                }`}
              >
                {/* Recommended Badge */}
                {isRecommended && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <Badge className="bg-green-500 hover:bg-green-600 gap-1">
                      <Star className="w-3 h-3" />
                      Recommended
                    </Badge>
                  </div>
                )}

                {/* Selected Badge */}
                {isSelected && !isRecommended && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <Badge className="bg-blue-500 hover:bg-blue-600 gap-1">
                      <CheckCircle2 className="w-3 h-3" />
                      Selected
                    </Badge>
                  </div>
                )}

                {/* Carrier Info */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {getCarrierIcon(quote.carrier_type)}
                    <span className="font-semibold">{quote.carrier_name}</span>
                  </div>
                  <Badge variant={getTypeBadgeVariant(quote.carrier_type)}>
                    {quote.carrier_type}
                  </Badge>
                </div>

                {/* Price & ETA */}
                <div className="space-y-2 mb-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-muted-foreground">Price</span>
                    <span className="font-bold text-lg">
                      {formatCurrency(quote.extracted_price, quote.currency)}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-muted-foreground">Delivery</span>
                    <span className="font-medium">{quote.extracted_eta_days} days</span>
                  </div>
                </div>

                {/* Confidence Score */}
                <div className="flex items-center gap-2 text-xs text-muted-foreground mb-3">
                  <div className="flex-1 bg-muted rounded-full h-2 overflow-hidden">
                    <div
                      className="h-full bg-primary rounded-full"
                      style={{ width: `${quote.confidence_score * 100}%` }}
                    />
                  </div>
                  <span>{Math.round(quote.confidence_score * 100)}% confidence</span>
                </div>

                {/* Action Button */}
                {onSelect && !isSelected && (
                  <Button
                    className="w-full"
                    variant={isRecommended ? "default" : "outline"}
                    size="sm"
                    onClick={() => onSelect(quote.id)}
                    disabled={isLoading}
                  >
                    {isRecommended ? "Select Recommended" : "Select This Quote"}
                  </Button>
                )}

                {/* Selection Reason */}
                {quote.notes && (
                  <p className="mt-2 text-xs text-muted-foreground italic">
                    {quote.notes}
                  </p>
                )}
              </div>
            );
          })}
        </div>

        {/* Summary */}
        <div className="mt-4 p-3 bg-muted rounded-lg">
          <h4 className="text-sm font-medium mb-2">Decision Summary</h4>
          <p className="text-sm text-muted-foreground">
            {urgency_score > 80
              ? `Critical urgency detected. The system prioritized speed over cost, recommending the fastest delivery option.`
              : urgency_score > 50
              ? `Medium urgency. The system balanced cost and speed for optimal value.`
              : `Low urgency. The system prioritized the most economical option.`}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
