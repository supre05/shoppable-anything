import { useEffect, useRef } from "react";
import * as d3 from "d3";

/**
 * D3 force-directed graph rendered directly from the tags table
 * (nodes = users/creators, edges = "tagged" relationships).
 * Genuinely relational, multi-user visualization — the thing a
 * single-user personalization system has no data model to produce.
 */
export default function StyleCircleGraph({ nodes, edges, width = 340, height = 320 }) {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!nodes?.length) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const nodeData = nodes.map((n) => ({ ...n }));
    const linkData = edges.map((e) => ({ ...e }));

    const color = (type) =>
      type === "self" ? "#FF3F6C" : type === "creator" ? "#282C3F" : "#94969F";

    const simulation = d3
      .forceSimulation(nodeData)
      .force("link", d3.forceLink(linkData).id((d) => d.id).distance(70))
      .force("charge", d3.forceManyBody().strength(-160))
      .force("center", d3.forceCenter(width / 2, height / 2));

    const link = svg
      .append("g")
      .selectAll("line")
      .data(linkData)
      .join("line")
      .attr("stroke", "#E0E0E0")
      .attr("stroke-width", 1.5);

    const node = svg
      .append("g")
      .selectAll("circle")
      .data(nodeData)
      .join("circle")
      .attr("r", (d) => (d.type === "self" ? 14 : 10))
      .attr("fill", (d) => color(d.type));

    const label = svg
      .append("g")
      .selectAll("text")
      .data(nodeData)
      .join("text")
      .text((d) => d.label)
      .attr("font-size", 10)
      .attr("dy", -14)
      .attr("text-anchor", "middle")
      .attr("fill", "#282C3F");

    simulation.on("tick", () => {
      link
        .attr("x1", (d) => d.source.x)
        .attr("y1", (d) => d.source.y)
        .attr("x2", (d) => d.target.x)
        .attr("y2", (d) => d.target.y);
      node.attr("cx", (d) => d.x).attr("cy", (d) => d.y);
      label.attr("x", (d) => d.x).attr("y", (d) => d.y);
    });

    return () => simulation.stop();
  }, [nodes, edges, width, height]);

  if (!nodes?.length) {
    return <p className="text-sm text-myntra-gray">No connections yet — tag a look to start your Style Circle.</p>;
  }

  return <svg ref={svgRef} width={width} height={height} />;
}
