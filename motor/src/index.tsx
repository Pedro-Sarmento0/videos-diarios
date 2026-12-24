import React from "react";
import { Composition, registerRoot } from "remotion";
import { Video, Historia, FPS } from "./Video";

const vazio: Historia = { elenco: {}, cenas: [{ local: "sala", luz: "dia", camera: "geral", frames: 48, personagens: [], objetos: [] }] };
const Root: React.FC = () => (
  <Composition id="Video" component={Video} fps={FPS} width={720} height={1280} durationInFrames={48} defaultProps={vazio}
    calculateMetadata={({ props }) => ({ durationInFrames: props.cenas.reduce((a, c) => a + c.frames, 0) })} />
);
registerRoot(Root);
