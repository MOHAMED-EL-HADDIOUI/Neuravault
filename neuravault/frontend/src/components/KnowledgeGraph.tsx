'use client';

import React, { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';
import { getKnowledgeGraph } from '@/lib/api';
import { useTheme } from '@/lib/theme';
import { logger } from '@/lib/logger';
import { Network, AlertCircle, RefreshCw } from 'lucide-react';

interface Node {
  id: string;
  title: string;
  source_type: string;
  group?: number;
}

interface Link {
  source: string;
  target: string;
  value: number;
}

interface GraphData {
  nodes: Node[];
  links: Link[];
}

interface Props {
  vaultId: string;
  width?: number;
  height?: number;
}

export function KnowledgeGraph({ vaultId, width = 800, height = 600 }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';

  const loadGraph = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await getKnowledgeGraph(vaultId);
      setGraphData(data);
    } catch (err) {
      logger.error('Failed to load graph', err, { vaultId });
      setError('Failed to load knowledge graph. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadGraph();
  }, [vaultId]);

  useEffect(() => {
    if (!graphData || !svgRef.current || !containerRef.current) return;

    // Clear previous SVG content
    d3.select(svgRef.current).selectAll('*').remove();

    // Remove existing tooltip if any
    d3.select(containerRef.current).selectAll('.graph-tooltip').remove();

    // Color scheme based on theme
    const colors = {
      node: isDark ? '#60a5fa' : '#3b82f6',
      nodeStroke: isDark ? '#1e293b' : '#ffffff',
      link: isDark ? '#334155' : '#93c5fd',
      tooltipBg: isDark ? '#1e293b' : '#ffffff',
      tooltipText: isDark ? '#f1f5f9' : '#1e293b',
      tooltipBorder: isDark ? '#475569' : '#e2e8f0',
      background: isDark ? '#0f172a' : '#f8fafc',
      statBg: isDark ? '#1e293b' : '#ffffff',
      statBorder: isDark ? '#475569' : '#e2e8f0',
      statText: isDark ? '#cbd5e1' : '#475569',
    };

    // Create SVG
    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height)
      .attr('viewBox', [0, 0, width, height])
      .attr('role', 'img')
      .attr('aria-label', 'Knowledge graph visualization showing connections between documents');

    // Create tooltip
    const tooltip = d3.select(containerRef.current)
      .append('div')
      .attr('class', 'graph-tooltip absolute px-3 py-2 rounded-lg shadow-lg text-sm pointer-events-none opacity-0 transition-opacity z-10')
      .style('background-color', colors.tooltipBg)
      .style('color', colors.tooltipText)
      .style('border', `1px solid ${colors.tooltipBorder}`);

    const showTooltip = (d: Node, left: string, top: string) => {
      tooltip.style('opacity', 1).style('left', left).style('top', top);
      tooltip.selectAll('*').remove();
      tooltip.append('strong').text(d.title);
      tooltip.append('div').text(d.source_type);
    };

    // Force simulation
    const simulation = d3.forceSimulation(graphData.nodes as any)
      .force('link', d3.forceLink(graphData.links).id((d: any) => d.id).distance((d: any) => 200 * (1 - d.value)))
      .force('charge', d3.forceManyBody().strength(-300))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide(30));

    // Draw links
    const link = svg.append('g')
      .attr('class', 'links')
      .attr('aria-hidden', 'true')
      .selectAll('line')
      .data(graphData.links)
      .join('line')
      .attr('stroke', colors.link)
      .attr('stroke-opacity', (d: Link) => d.value * 0.6)
      .attr('stroke-width', (d: Link) => Math.sqrt(d.value) * 2);

    // Draw nodes
    const node = svg.append('g')
      .attr('class', 'nodes')
      .selectAll('circle')
      .data(graphData.nodes)
      .join('circle')
      .attr('r', 15)
      .attr('fill', colors.node)
      .attr('stroke', colors.nodeStroke)
      .attr('stroke-width', 2)
      .attr('tabindex', 0)
      .attr('role', 'button')
      .attr('aria-label', (d: Node) => `Node: ${d.title}, type: ${d.source_type}`)
      .style('cursor', 'pointer')
      .on('focus', function(event: FocusEvent, d: Node) {
        showTooltip(d, '50%', '50%');
        setSelectedNode(d);
      })
      .on('blur', function() {
        tooltip.style('opacity', 0);
      })
      .on('keydown', function(event: KeyboardEvent, d: Node) {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          // Navigate to document
          logger.debug('Navigate to document', { documentId: d.id });
        }
      })
      .call(d3.drag<SVGCircleElement, Node>()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended) as any);

    // Add tooltips for mouse
    node.on('mouseover', (event: MouseEvent, d: Node) => {
      showTooltip(d, `${event.offsetX + 10}px`, `${event.offsetY - 10}px`);
      setSelectedNode(d);
    })
    .on('mouseout', () => {
      tooltip.style('opacity', 0);
    });

    // Tick function
    simulation.on('tick', () => {
      link
        .attr('x1', (d: any) => d.source.x)
        .attr('y1', (d: any) => d.source.y)
        .attr('x2', (d: any) => d.target.x)
        .attr('y2', (d: any) => d.target.y);

      node
        .attr('cx', (d: any) => d.x)
        .attr('cy', (d: any) => d.y);
    });

    // Drag functions
    function dragstarted(event: any) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      event.subject.fx = event.subject.x;
      event.subject.fy = event.subject.y;
    }

    function dragged(event: any) {
      event.subject.fx = event.x;
      event.subject.fy = event.y;
    }

    function dragended(event: any) {
      if (!event.active) simulation.alphaTarget(0);
      event.subject.fx = null;
      event.subject.fy = null;
    }

    return () => {
      simulation.stop();
    };
  }, [graphData, width, height, isDark]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96 bg-muted rounded-lg" role="status" aria-label="Loading knowledge graph">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-2"></div>
          <p className="text-muted-foreground">Building knowledge graph...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96 bg-muted rounded-lg border border-border">
        <div className="text-center px-4">
          <div className="w-16 h-16 rounded-2xl bg-destructive/10 flex items-center justify-center mx-auto mb-4">
            <AlertCircle className="w-8 h-8 text-destructive" />
          </div>
          <h3 className="text-lg font-semibold text-foreground mb-2">Graph Error</h3>
          <p className="text-muted-foreground mb-4 max-w-sm">{error}</p>
          <button
            onClick={loadGraph}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-xl hover:bg-primary/90 transition-colors font-medium inline-flex items-center gap-2 text-sm"
          >
            <RefreshCw className="w-4 h-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!graphData || graphData.nodes.length === 0) {
    return (
      <div className="flex items-center justify-center h-96 bg-muted rounded-lg border border-border">
        <div className="text-center px-4">
          <div className="w-16 h-16 rounded-2xl bg-muted flex items-center justify-center mx-auto mb-4">
            <Network className="w-8 h-8 text-muted-foreground opacity-50" />
          </div>
          <h3 className="text-lg font-semibold text-foreground mb-2">No connections yet</h3>
          <p className="text-muted-foreground max-w-sm">
            Upload more documents to your vault. Connections will appear when documents share similar content.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div ref={containerRef} id="graph-container" className="relative bg-muted rounded-lg border border-border overflow-hidden">
      <svg ref={svgRef} />
      {graphData && (
        <div className="absolute bottom-4 left-4 bg-card px-3 py-2 rounded-lg border border-border text-sm">
          <div className="text-muted-foreground"><strong className="text-foreground">Nodes:</strong> {graphData.nodes.length}</div>
          <div className="text-muted-foreground"><strong className="text-foreground">Connections:</strong> {graphData.links.length}</div>
        </div>
      )}
    </div>
  );
}
