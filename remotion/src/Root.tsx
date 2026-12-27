// Every composition in this repo is a vertical Short, 1080 x 1920 at 30 fps. Each one is driven by a props file
// (see docs/FOLD_ENGINE.md and the comment block at the top of each engine). The checks stop a render whose timing is wrong.
import React from 'react';
import {Composition} from 'remotion';
import {FoldStrip, checkFoldStrip} from './FoldStrip';
import {FoldCrate, checkFoldCrate} from './FoldCrate';
import {FoldTorch, checkFoldTorch} from './FoldTorch';
import {RoomWalkComposition} from './RoomWalk';

export const RemotionRoot: React.FC = () => <>
  <Composition id="FoldStrip" component={FoldStrip as any} durationInFrames={90} fps={30} width={1080} height={1920}
    defaultProps={{durationInFrames: 90, panels: [{layers: [{drawing: {}}]}, {foldAt: 30, layers: [{drawing: {}}]}]}}
    calculateMetadata={({props}: any) => { checkFoldStrip(props); return {durationInFrames: props.durationInFrames}; }} />
  <Composition id="FoldCrate" component={FoldCrate as any} durationInFrames={90} fps={30} width={1080} height={1920}
    defaultProps={{durationInFrames: 140, form: {fields: [], blank: {label: 'CONTENTS', value: 'TEST', typeAt: 64}}, layers: [{openAt: 20, layers: [], form: true}, {layers: []}], refold: {at: 86, fallback: true}}}
    calculateMetadata={({props}: any) => { checkFoldCrate(props); return {durationInFrames: props.durationInFrames}; }} />
  <Composition id="FoldTorch" component={FoldTorch as any} durationInFrames={90} fps={30} width={1080} height={1920}
    defaultProps={{durationInFrames: 248, page: {src: 'fold/paper_fibre.png'}, under: {}, folds: {top: {at: 20}, bottom: {at: 60}, side: {at: 110}}, torch: {keys: [{frame: 0, x: 470, y: 615, r: 480}]}, refold: {at: 170, fallback: true}}}
    calculateMetadata={({props}: any) => { checkFoldTorch(props); return {durationInFrames: props.durationInFrames}; }} />
  {RoomWalkComposition}
</>;
