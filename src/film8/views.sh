#!/bin/bash
# views.sh NAME WxH id... — goes to the live stops one after the other and takes a picture of each
n=$1; s=$2; shift 2; A=("wait:2" "js:window.__cell.explore()"); for i in "$@"; do A+=("js:(()=>{const c=window.__cell,s=c.TOUR.find(q=>q.id==='$i');c.ST.begin(s);c.aimSun(c.ST.pose(s).a);c.place(c.ST.pose(s));c.controls.update();return c.state.D})()" "wait:1.6" "shot:${n}_$i"); done; ~/living_cell/real/pg.sh $n $s "${A[@]}"
