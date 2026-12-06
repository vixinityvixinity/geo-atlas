/* Greedy screen-space labels, with a broad phase shared by alternate placements. */
class ScreenLabelIndex {
  constructor() {
    this.cells = new Map();
    this.size = 64;
  }

  keys({x,y,w,h}) {
    const keys = [];
    for (let row=Math.floor(y/this.size); row<=Math.floor((y+h)/this.size); row++) {
      for (let col=Math.floor(x/this.size); col<=Math.floor((x+w)/this.size); col++) {
        keys.push(key(col,row));
      }
    }
    return keys;
  }

  reserveControls() {
    const canvasBox=canvas.getBoundingClientRect();
    const controls=[$('mapHeading'),$('reset'),$('fit').parentElement];
    if (mobile.matches) controls.push($('inspector'));
    for (const control of controls) {
      const rect=control.getBoundingClientRect();
      if (!rect.width || !rect.height) continue;
      const box={x:rect.left-canvasBox.left-3,y:rect.top-canvasBox.top-3,w:rect.width+6,h:rect.height+6};
      for (const cell of this.keys(box)) add(this.cells,cell,box);
    }
  }

  place(point,radius,width,preferredY) {
    const height = 19;
    const gap = radius+4;
    const center = point.x-width/2;
    const options = [[center,preferredY],[center,point.y+gap],
      [point.x+gap,point.y-height/2],[point.x-gap-width,point.y-height/2],
      [center,point.y-gap-height]];
    for (const [x,y] of options) {
      if (x<0 || y<0 || x+width>W || y+height>H) continue;
      const box={x,y,w:width,h:height};
      const padded={x:x-2,y:y-2,w:width+4,h:height+4};
      const keys=this.keys(padded);
      const blocked=keys.some(cell=>(this.cells.get(cell)||[]).some(other=>
        x<other.x+other.w && x+width>other.x && y<other.y+other.h && y+height>other.y));
      if (blocked) continue;
      for (const cell of keys) add(this.cells,cell,padded);
      return box;
    }
    return null;
  }
}
