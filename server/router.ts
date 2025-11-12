// Type definitions for the flowchart nodes
// In a real application, this would be part of your server router

export interface FlowchartNode {
  id: number;
  nodeId: string;
  title: string;
  description: string | null;
  content: string | null;
  agentScript: string | null;
  decisionTriggers: string | null;
  nextNodes: string | null;
  position: string | null;
  nodeType: 'start' | 'decision' | 'action' | 'end';
  orderIndex: number;
  isActive: boolean;
}
