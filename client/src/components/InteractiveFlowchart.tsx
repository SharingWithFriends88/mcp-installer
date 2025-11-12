import { useState, useEffect, useRef } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import {
  ZoomIn,
  ZoomOut,
  Maximize2,
  Home,
  Search,
  X,
  ChevronRight,
  Phone,
  GitBranch,
  PlayCircle,
  StopCircle,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { trpc } from '@/lib/trpc';
import type { FlowchartNode } from '../../../server/router';

interface Position {
  x: number;
  y: number;
}

interface Edge {
  from: string;
  to: string;
  label?: string;
}

type EnhancedFlowchartNode = FlowchartNode & {
  pos: Position;
  nextNodeIds: string[];
};

export default function InteractiveFlowchart() {
  const [selectedNode, setSelectedNode] = useState<EnhancedFlowchartNode | null>(null);
  const [currentPath, setCurrentPath] = useState<string[]>(['START-001']);
  const [scale, setScale] = useState(0.6);
  const [translate, setTranslate] = useState({ x: 50, y: 50 });
  const [searchQuery, setSearchQuery] = useState('');
  const [highlightedNodes, setHighlightedNodes] = useState<string[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

  const stageRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  // Fetch flowchart nodes
  const { data: nodes = [], isLoading } = trpc.training.getFlowchartNodes.useQuery();

  // Parse positions and next nodes
  const nodesWithPositions: EnhancedFlowchartNode[] = nodes.map((node: FlowchartNode) => ({
    ...node,
    pos: node.position ? JSON.parse(node.position) as Position : { x: 0, y: 0 },
    nextNodeIds: node.nextNodes ? JSON.parse(node.nextNodes) as string[] : [],
  }));

  // Create edges
  const edges: Edge[] = [];
  nodesWithPositions.forEach((node: EnhancedFlowchartNode) => {
    node.nextNodeIds.forEach((nextId: string) => {
      edges.push({ from: node.nodeId, to: nextId });
    });
  });

  // Find node by ID
  const findNode = (nodeId: string): EnhancedFlowchartNode | undefined =>
    nodesWithPositions.find((n: EnhancedFlowchartNode) => n.nodeId === nodeId);

  // Handle search
  useEffect(() => {
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      const matches = nodesWithPositions.filter((node: FlowchartNode) =>
        node.nodeId.toLowerCase().includes(query) ||
        node.title.toLowerCase().includes(query) ||
        node.description?.toLowerCase().includes(query) ||
        node.content?.toLowerCase().includes(query)
      );
      setHighlightedNodes(matches.map((n: FlowchartNode) => n.nodeId));
    } else {
      setHighlightedNodes([]);
    }
  }, [searchQuery, nodes]);

  // Zoom controls
  const zoomIn = () => setScale(prev => Math.min(prev + 0.1, 2));
  const zoomOut = () => setScale(prev => Math.max(prev - 0.1, 0.3));
  const resetView = () => {
    setScale(0.6);
    setTranslate({ x: 50, y: 50 });
  };

  // Pan controls
  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.target === stageRef.current || (e.target as HTMLElement).closest('svg')) {
      setIsDragging(true);
      setDragStart({ x: e.clientX - translate.x, y: e.clientY - translate.y });
    }
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isDragging) {
      setTranslate({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y,
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  // Navigate to node
  const navigateToNode = (nodeId: string) => {
    const node = findNode(nodeId);
    if (node) {
      setCurrentPath(prev => [...prev, nodeId]);
      setSelectedNode(node);

      // Center on node
      const centerX = window.innerWidth / 2 - node.pos.x * scale;
      const centerY = window.innerHeight / 2 - node.pos.y * scale;
      setTranslate({ x: centerX, y: centerY });
    }
  };

  // Reset journey
  const resetJourney = () => {
    setCurrentPath(['START-001']);
    const startNode = findNode('START-001');
    if (startNode) {
      setSelectedNode(startNode);
    }
  };

  // Get node color based on type
  const getNodeColor = (type: string) => {
    switch (type) {
      case 'start': return 'bg-green-100 border-green-400 dark:bg-green-950 dark:border-green-600';
      case 'decision': return 'bg-purple-100 border-purple-400 dark:bg-purple-950 dark:border-purple-600';
      case 'action': return 'bg-blue-100 border-blue-400 dark:bg-blue-950 dark:border-blue-600';
      case 'end': return 'bg-red-100 border-red-400 dark:bg-red-950 dark:border-red-600';
      default: return 'bg-gray-100 border-gray-400 dark:bg-gray-800 dark:border-gray-600';
    }
  };

  // Get node icon
  const getNodeIcon = (type: string) => {
    switch (type) {
      case 'start': return <PlayCircle className="w-4 h-4" />;
      case 'decision': return <GitBranch className="w-4 h-4" />;
      case 'action': return <Phone className="w-4 h-4" />;
      case 'end': return <StopCircle className="w-4 h-4" />;
      default: return null;
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center space-y-4">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto" />
          <p className="text-muted-foreground">Loading flowchart...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative h-screen bg-background overflow-hidden">
      {/* Header */}
      <div className="absolute top-0 left-0 right-0 z-10 bg-background/95 backdrop-blur border-b">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center gap-4">
            <h1 className="text-2xl font-bold">CE Triage Navigator</h1>
            <Badge variant="outline">V003</Badge>
          </div>

          {/* Search */}
          <div className="flex items-center gap-2 flex-1 max-w-md mx-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Search nodes..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9"
              />
              {searchQuery && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="absolute right-1 top-1/2 -translate-y-1/2 h-7 w-7 p-0"
                  onClick={() => setSearchQuery('')}
                >
                  <X className="w-4 h-4" />
                </Button>
              )}
            </div>
            {highlightedNodes.length > 0 && (
              <span className="text-sm text-muted-foreground whitespace-nowrap">
                {highlightedNodes.length} match{highlightedNodes.length !== 1 ? 'es' : ''}
              </span>
            )}
          </div>

          {/* Legend */}
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-2">
              <PlayCircle className="w-4 h-4 text-green-600" />
              <span>Start</span>
            </div>
            <div className="flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-purple-600" />
              <span>Decision</span>
            </div>
            <div className="flex items-center gap-2">
              <Phone className="w-4 h-4 text-blue-600" />
              <span>Action</span>
            </div>
            <div className="flex items-center gap-2">
              <StopCircle className="w-4 h-4 text-red-600" />
              <span>End</span>
            </div>
          </div>
        </div>

        {/* Current Path */}
        {currentPath.length > 1 && (
          <div className="px-4 pb-3 flex items-center gap-2 overflow-x-auto">
            <span className="text-sm text-muted-foreground">Path:</span>
            {currentPath.map((nodeId, i) => {
              const node = findNode(nodeId);
              return (
                <div key={i} className="flex items-center gap-2 shrink-0">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigateToNode(nodeId)}
                    className="h-7"
                  >
                    {node?.title || nodeId}
                  </Button>
                  {i < currentPath.length - 1 && (
                    <ChevronRight className="w-4 h-4 text-muted-foreground" />
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Zoom Controls */}
      <div className="absolute left-4 bottom-4 z-10 flex flex-col gap-2">
        <Button variant="outline" size="icon" onClick={zoomIn}>
          <ZoomIn className="w-4 h-4" />
        </Button>
        <Button variant="outline" size="icon" onClick={zoomOut}>
          <ZoomOut className="w-4 h-4" />
        </Button>
        <Button variant="outline" size="icon" onClick={resetView}>
          <Maximize2 className="w-4 h-4" />
        </Button>
        <Button variant="outline" size="icon" onClick={resetJourney}>
          <Home className="w-4 h-4" />
        </Button>
        <div className="px-3 py-1 bg-background border rounded-md text-sm">
          {Math.round(scale * 100)}%
        </div>
      </div>

      {/* Canvas */}
      <div
        ref={stageRef}
        className={cn("absolute inset-0 mt-[120px]", isDragging && "cursor-grabbing")}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        <div
          style={{
            transform: `translate(${translate.x}px, ${translate.y}px) scale(${scale})`,
            transformOrigin: '0 0',
            width: '3600px',
            height: '2400px',
            position: 'relative',
          }}
        >
          {/* SVG for edges */}
          <svg
            ref={svgRef}
            className="absolute inset-0 pointer-events-none"
            style={{ width: '3600px', height: '2400px' }}
          >
            <defs>
              <marker
                id="arrowhead"
                markerWidth="10"
                markerHeight="10"
                refX="9"
                refY="3"
                orient="auto"
              >
                <polygon points="0 0, 10 3, 0 6" fill="#6571a8" />
              </marker>
            </defs>
            {edges.map((edge, i) => {
              const fromNode = findNode(edge.from);
              const toNode = findNode(edge.to);
              if (!fromNode || !toNode) return null;

              const x1 = fromNode.pos.x + 160; // node width/2
              const y1 = fromNode.pos.y + 40;  // node height/2
              const x2 = toNode.pos.x;
              const y2 = toNode.pos.y + 40;
              const mx = (x1 + x2) / 2;

              const isInPath = currentPath.includes(edge.from) && currentPath.includes(edge.to);

              return (
                <g key={i}>
                  <path
                    d={`M ${x1},${y1} C ${mx},${y1} ${mx},${y2} ${x2},${y2}`}
                    stroke={isInPath ? '#3b82f6' : '#6571a8'}
                    strokeWidth={isInPath ? 3 : 2}
                    fill="none"
                    markerEnd="url(#arrowhead)"
                    opacity={isInPath ? 1 : 0.5}
                  />
                </g>
              );
            })}
          </svg>

          {/* Nodes */}
          {nodesWithPositions.map((node: EnhancedFlowchartNode) => {
            const isSelected = selectedNode?.nodeId === node.nodeId;
            const isInPath = currentPath.includes(node.nodeId);
            const isHighlighted = highlightedNodes.includes(node.nodeId);
            const isCurrent = currentPath[currentPath.length - 1] === node.nodeId;

            return (
              <button
                key={node.id}
                className={cn(
                  "absolute p-4 rounded-lg border-2 transition-all duration-200",
                  "hover:shadow-lg hover:scale-105 active:scale-95",
                  "cursor-pointer text-left",
                  getNodeColor(node.nodeType),
                  isSelected && "ring-2 ring-primary ring-offset-2",
                  isInPath && "ring-1 ring-blue-500",
                  isCurrent && "ring-2 ring-green-500 animate-pulse",
                  isHighlighted && "ring-2 ring-yellow-500"
                )}
                style={{
                  left: `${node.pos.x}px`,
                  top: `${node.pos.y}px`,
                  minWidth: '220px',
                  maxWidth: '320px',
                }}
                onClick={() => {
                  setSelectedNode(node);
                  if (!isInPath) {
                    setCurrentPath(prev => [...prev, node.nodeId]);
                  }
                }}
              >
                <div className="flex items-start gap-2">
                  {getNodeIcon(node.nodeType)}
                  <div className="flex-1 min-w-0">
                    <div className="font-bold text-sm mb-1 line-clamp-2">
                      {node.title}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {node.nodeId} • {node.nodeType}
                    </div>
                  </div>
                </div>
                {node.nextNodeIds.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {node.nextNodeIds.map((nextId: string, i: number) => {
                      const nextNode = findNode(nextId);
                      return (
                        <span
                          key={i}
                          className="text-xs px-2 py-0.5 bg-background/50 rounded border"
                        >
                          → {nextNode?.title || nextId}
                        </span>
                      );
                    })}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Node Detail Sheet */}
      <Sheet open={!!selectedNode} onOpenChange={(open) => !open && setSelectedNode(null)}>
        <SheetContent className="w-full sm:max-w-2xl overflow-y-auto">
          {selectedNode && (
            <>
              <SheetHeader>
                <div className="flex items-start gap-3">
                  {getNodeIcon(selectedNode.nodeType)}
                  <div className="flex-1">
                    <SheetTitle>{selectedNode.title}</SheetTitle>
                    <SheetDescription>
                      {selectedNode.nodeId} • {selectedNode.nodeType}
                    </SheetDescription>
                  </div>
                </div>
              </SheetHeader>

              <div className="mt-6 space-y-6">
                {selectedNode.description && (
                  <div>
                    <h3 className="font-semibold mb-2">Description</h3>
                    <p className="text-sm text-muted-foreground">
                      {selectedNode.description}
                    </p>
                  </div>
                )}

                {selectedNode.content && (
                  <div>
                    <h3 className="font-semibold mb-2">Content</h3>
                    <div className="prose prose-sm dark:prose-invert max-w-none">
                      <div
                        className="text-sm"
                        dangerouslySetInnerHTML={{
                          __html: selectedNode.content.replace(/\n/g, '<br/>')
                        }}
                      />
                    </div>
                  </div>
                )}

                {selectedNode.agentScript && (
                  <div>
                    <h3 className="font-semibold mb-2">📞 Agent Script</h3>
                    <Card className="p-4 bg-blue-50 dark:bg-blue-950">
                      <pre className="text-sm whitespace-pre-wrap font-sans">
                        {selectedNode.agentScript}
                      </pre>
                    </Card>
                  </div>
                )}

                {selectedNode.decisionTriggers && (
                  <div>
                    <h3 className="font-semibold mb-2">🎯 Decision Triggers</h3>
                    <Card className="p-4 bg-purple-50 dark:bg-purple-950">
                      <pre className="text-sm whitespace-pre-wrap font-sans">
                        {selectedNode.decisionTriggers}
                      </pre>
                    </Card>
                  </div>
                )}

                {selectedNode.nextNodeIds.length > 0 && (
                  <div>
                    <h3 className="font-semibold mb-2">Next Steps</h3>
                    <div className="space-y-2">
                      {selectedNode.nextNodeIds.map((nextId: string) => {
                        const nextNode = findNode(nextId);
                        if (!nextNode) return null;

                        return (
                          <Button
                            key={nextId}
                            variant="outline"
                            className="w-full justify-start"
                            onClick={() => {
                              navigateToNode(nextId);
                              setSelectedNode(null);
                            }}
                          >
                            <ChevronRight className="w-4 h-4 mr-2" />
                            {nextNode.title}
                          </Button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
