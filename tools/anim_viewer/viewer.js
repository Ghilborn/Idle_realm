/* Hero animation rebuild comparison viewer.
 *
 * Three panes play the same animation side by side:
 *   current  - the sprite sheet the game ships now (or an optional 3D "<anim>_current" clip)
 *   scratch  - the new from-scratch 3D clip
 *   lib      - the new library-based 3D clip (KayKit Character Animations, CC0)
 *
 * Data lives in data/ (see index.json, sprites.json). Prop matrices in the per-clip JSON
 * files are in Blender space (Z up, hero faces -Y); they are converted to three.js space
 * (Y up, hero faces +Z) with M_three = C * M_blender * C^-1.
 */
(function () {
  'use strict';

  var DATA = 'data/';
  var VERSIONS = ['current', 'scratch', 'lib'];
  var ANIM_LABEL = { bow: 'Bow shot', mine: 'Pickaxe mining', pole: 'Bardiche chop' };
  var ITEM_PROPS = ['pickaxe', 'bardiche', 'bow'];
  var IGNORED_PROPS = { string_top: true, string_bot: true };

  var state = {
    anim: 'bow',
    sex: 'female',
    playing: true,
    speed: 1,
    preset: 'threequarter',
    dir: 'SE',
    currentMode: '3d',
    currentPref: '3d'       // the Current pane plays the body's own clip from the .glb when there is one
  };

  if (typeof THREE === 'undefined') {
    document.getElementById('status').textContent = 'Could not load three.js from the CDN.';
    return;
  }
  if (THREE.ColorManagement) THREE.ColorManagement.legacyMode = false;

  // ---------------------------------------------------------------------------
  // Small helpers
  // ---------------------------------------------------------------------------

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  var statusEl = $('#status');
  var activeLoads = {};
  var statusError = '';

  function mb(bytes) { return (bytes / 1048576).toFixed(1); }

  function renderStatus() {
    var parts = [];
    Object.keys(activeLoads).forEach(function (k) {
      var l = activeLoads[k];
      if (l.total && l.got <= l.total) parts.push('Loading ' + l.label + ' ' + mb(l.got) + ' / ' + mb(l.total) + ' MB');
      else parts.push('Loading ' + l.label + ' ' + mb(l.got) + ' MB');
    });
    if (parts.length) {
      statusEl.textContent = parts.join(' · ');
      statusEl.classList.remove('err');
    } else {
      statusEl.textContent = statusError;
      statusEl.classList.toggle('err', !!statusError);
    }
  }

  function fetchJSON(url) {
    return fetch(url).then(function (res) {
      if (!res.ok) throw new Error(url + ' (HTTP ' + res.status + ')');
      return res.json();
    });
  }

  /** Fetch a binary file, reporting streamed byte counts to the status line. */
  function fetchBuffer(url, label) {
    var key = url;
    return fetch(url).then(function (res) {
      if (!res.ok) throw new Error(url + ' (HTTP ' + res.status + ')');
      var total = Number(res.headers.get('Content-Length')) || 0;
      if (!res.body || !res.body.getReader) return res.arrayBuffer();
      activeLoads[key] = { label: label, got: 0, total: total };
      renderStatus();
      var reader = res.body.getReader();
      var chunks = [];
      var got = 0;
      function pump() {
        return reader.read().then(function (r) {
          if (r.done) {
            var out = new Uint8Array(got);
            var off = 0;
            for (var i = 0; i < chunks.length; i++) { out.set(chunks[i], off); off += chunks[i].length; }
            return out.buffer;
          }
          chunks.push(r.value);
          got += r.value.length;
          activeLoads[key].got = got;
          renderStatus();
          return pump();
        });
      }
      return pump();
    }).then(function (buf) {
      delete activeLoads[key];
      renderStatus();
      return buf;
    }, function (err) {
      delete activeLoads[key];
      renderStatus();
      throw err;
    });
  }

  /** Decode base64 text to bytes without fetch() (the page's security rules block fetching data: URIs). */
  function b64ToBytes(b64) {
    var bin = atob(b64), n = bin.length, out = new Uint8Array(n);
    for (var i = 0; i < n; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  /** A .gltf.json with its buffer inlined as base64 is repacked into binary glTF in memory, so the loader never has
   *  to fetch a data: URI. A real .glb passes straight through. */
  function toGLB(buffer) {
    var head = new Uint8Array(buffer, 0, 4);
    if (head[0] === 0x67 && head[1] === 0x6C && head[2] === 0x54 && head[3] === 0x46) return buffer;   // "glTF"
    var json = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer)));
    var bin = null;
    if (json.buffers && json.buffers.length === 1 && /^data:/.test(json.buffers[0].uri || '')) {
      var uri = json.buffers[0].uri;
      bin = b64ToBytes(uri.slice(uri.indexOf(',') + 1));
      delete json.buffers[0].uri;
      json.buffers[0].byteLength = bin.length;
    }
    var enc = new TextEncoder().encode(JSON.stringify(json));
    var jlen = (enc.length + 3) & ~3;
    var blen = bin ? (bin.length + 3) & ~3 : 0;
    var total = 12 + 8 + jlen + (bin ? 8 + blen : 0);
    var out = new ArrayBuffer(total);
    var dv = new DataView(out), u8 = new Uint8Array(out);
    dv.setUint32(0, 0x46546C67, true); dv.setUint32(4, 2, true); dv.setUint32(8, total, true);
    dv.setUint32(12, jlen, true); dv.setUint32(16, 0x4E4F534A, true);
    u8.set(enc, 20);
    for (var k = enc.length; k < jlen; k++) u8[20 + k] = 0x20;
    if (bin) {
      var o = 20 + jlen;
      dv.setUint32(o, blen, true); dv.setUint32(o + 4, 0x004E4942, true);
      u8.set(bin, o + 8);
    }
    return out;
  }

  function parseGLB(buffer) {
    return new Promise(function (resolve, reject) {
      var glb;
      try { glb = toGLB(buffer); } catch (e) { reject(e); return; }
      new THREE.GLTFLoader().parse(glb, DATA, resolve, reject);
    });
  }

  function loadImage(url) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.onload = function () { resolve(img); };
      img.onerror = function () { reject(new Error(url + ' did not load')); };
      img.src = url;
    });
  }

  // ---------------------------------------------------------------------------
  // Blender -> three conversion and per-frame prop tracks
  // ---------------------------------------------------------------------------

  var C = new THREE.Matrix4().set(
    1, 0, 0, 0,
    0, 0, 1, 0,
    0, -1, 0, 0,
    0, 0, 0, 1
  );
  var CINV = C.clone().invert();

  function convMatrix(rows) {
    var m = new THREE.Matrix4().set(
      rows[0][0], rows[0][1], rows[0][2], rows[0][3],
      rows[1][0], rows[1][1], rows[1][2], rows[1][3],
      rows[2][0], rows[2][1], rows[2][2], rows[2][3],
      rows[3][0], rows[3][1], rows[3][2], rows[3][3]
    );
    return new THREE.Matrix4().multiplyMatrices(C, m).multiply(CINV);
  }

  function convPoint(p, out) {
    return (out || new THREE.Vector3()).set(p[0], p[2], -p[1]);
  }

  /** Decompose a list of Blender matrices once into position / quaternion / scale arrays. */
  function buildPropTrack(list) {
    var n = list.length;
    var tr = {
      n: n,
      pos: new Float32Array(n * 3),
      quat: new Float32Array(n * 4),
      scl: new Float32Array(n * 3),
      hidden: new Uint8Array(n)
    };
    var p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    var prev = null;
    for (var i = 0; i < n; i++) {
      convMatrix(list[i]).decompose(p, q, s);
      var hidden = Math.max(Math.abs(s.x), Math.abs(s.y), Math.abs(s.z)) < 0.01;
      if (!hidden) {
        if (prev && prev.dot(q) < 0) q.set(-q.x, -q.y, -q.z, -q.w);
        prev = q.clone();
      }
      tr.hidden[i] = hidden ? 1 : 0;
      tr.pos[i * 3] = p.x; tr.pos[i * 3 + 1] = p.y; tr.pos[i * 3 + 2] = p.z;
      tr.quat[i * 4] = q.x; tr.quat[i * 4 + 1] = q.y; tr.quat[i * 4 + 2] = q.z; tr.quat[i * 4 + 3] = q.w;
      tr.scl[i * 3] = s.x; tr.scl[i * 3 + 1] = s.y; tr.scl[i * 3 + 2] = s.z;
    }
    return tr;
  }

  var _p0 = new THREE.Vector3(), _p1 = new THREE.Vector3();
  var _q0 = new THREE.Quaternion(), _q1 = new THREE.Quaternion();
  var _s0 = new THREE.Vector3(), _s1 = new THREE.Vector3();

  function frameIndices(f, n) {
    if (n <= 1) return [0, 0, 0];
    if (f < 0) f = 0;
    if (f > n - 1) f = n - 1;
    var i0 = Math.floor(f);
    var i1 = Math.min(i0 + 1, n - 1);
    return [i0, i1, f - i0];
  }

  /** Write the interpolated matrix for fractional frame f into out; returns false when hidden. */
  function sampleTrack(tr, f, out) {
    var ix = frameIndices(f, tr.n), i0 = ix[0], i1 = ix[1], a = ix[2];
    if (tr.hidden[i0] || tr.hidden[i1]) {
      // A show/hide switch is a step, never a blend (otherwise the arrow would fly in from its hidden spot).
      var i = a < 0.5 ? i0 : i1;
      if (tr.hidden[i]) return false;
      _p0.fromArray(tr.pos, i * 3); _q0.fromArray(tr.quat, i * 4); _s0.fromArray(tr.scl, i * 3);
      out.compose(_p0, _q0, _s0);
      return true;
    }
    _p0.fromArray(tr.pos, i0 * 3); _p1.fromArray(tr.pos, i1 * 3); _p0.lerp(_p1, a);
    _q0.fromArray(tr.quat, i0 * 4); _q1.fromArray(tr.quat, i1 * 4); _q0.slerp(_q1, a);
    _s0.fromArray(tr.scl, i0 * 3); _s1.fromArray(tr.scl, i1 * 3); _s0.lerp(_s1, a);
    out.compose(_p0, _q0, _s0);
    return true;
  }

  /** Prepare a clip JSON once: prop tracks, converted string points, rock. */
  function prepareClipData(json) {
    var prep = { fps: json.fps || 24, frames: json.frames || 0, tracks: {}, string: null, rock: null, arrowLen: json.arrow_len || 0.8 };
    var props = json.props || {};
    Object.keys(props).forEach(function (name) {
      if (IGNORED_PROPS[name]) return;
      if (!Array.isArray(props[name]) || !props[name].length) return;
      prep.tracks[name] = buildPropTrack(props[name]);
      if (!prep.frames) prep.frames = props[name].length;
    });
    if (Array.isArray(json.string) && json.string.length) {
      var n = json.string.length;
      var arr = new Float32Array(n * 9);
      var v = new THREE.Vector3();
      for (var i = 0; i < n; i++) {
        for (var k = 0; k < 3; k++) {
          convPoint(json.string[i][k], v);
          arr[i * 9 + k * 3] = v.x; arr[i * 9 + k * 3 + 1] = v.y; arr[i * 9 + k * 3 + 2] = v.z;
        }
      }
      prep.string = { n: n, pts: arr };
    }
    if (Array.isArray(json.rock) && json.rock.length >= 3) {
      var s = json.rock[1] || [1, 1, 1];
      prep.rock = {
        pos: convPoint(json.rock[0]),
        scale: new THREE.Vector3(s[0], s[2], s[1]),
        radius: Number(json.rock[2]) || 0.3
      };
    }
    return prep;
  }

  // ---------------------------------------------------------------------------
  // Data caches
  // ---------------------------------------------------------------------------

  var index = null;
  var sprites = null;
  var bodyBuffers = {};   // sex -> Promise<ArrayBuffer>
  var clipCache = {};     // file -> Promise<{json, prep}>
  var imageCache = {};    // png -> Promise<Image>
  var itemsPromise = null; // Promise<{name: Object3D template}>

  function getBodyBuffer(sex) {
    if (!bodyBuffers[sex]) {
      var file = index && index[sex] && index[sex].glb;
      if (!file) return Promise.reject(new Error('no body file for ' + sex));
      bodyBuffers[sex] = fetchBuffer(DATA + file, sex + ' body');
      bodyBuffers[sex].catch(function () { delete bodyBuffers[sex]; });
    }
    return bodyBuffers[sex];
  }

  function getClip(file) {
    if (!clipCache[file]) {
      clipCache[file] = fetchJSON(DATA + file).then(function (json) {
        return { json: json, prep: prepareClipData(json) };
      });
      clipCache[file].catch(function () { delete clipCache[file]; });
    }
    return clipCache[file];
  }

  function getImage(png) {
    if (!imageCache[png]) {
      imageCache[png] = loadImage(DATA + png);
      imageCache[png].catch(function () { delete imageCache[png]; });
    }
    return imageCache[png];
  }

  function getItems() {
    if (!itemsPromise) {
      var items = (index && index.items) || {};
      var names = Object.keys(items);
      itemsPromise = Promise.all(names.map(function (name) {
        return fetchBuffer(DATA + items[name], name).then(parseGLB).then(function (gltf) {
          gltf.scene.traverse(function (o) {
            if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
          });
          return [name, gltf.scene];
        }, function (err) {
          console.warn('Item failed to load:', name, err);
          return [name, null];
        });
      })).then(function (pairs) {
        var out = {};
        pairs.forEach(function (p) { if (p[1]) out[p[0]] = p[1]; });
        return out;
      });
    }
    return itemsPromise;
  }

  // ---------------------------------------------------------------------------
  // Shared camera and controls
  // ---------------------------------------------------------------------------

  var camera = new THREE.PerspectiveCamera(30, 1, 0.05, 100);
  var sharedTarget = new THREE.Vector3(0, 1, 0);
  var allControls = [];
  var dirty = true;

  var PRESETS = {
    front: [0, 0.12, 1],
    side: [-1, 0.12, 0],
    threequarter: [-0.62, 0.24, 0.78],
    top: [0, 1, 0.18],
    behind: [0, 0.12, -1]
  };

  function viewAspect() {
    var v = $('#pane-scratch [data-role=view]');
    var w = v.clientWidth || 1, h = v.clientHeight || 1;
    return w / h;
  }

  function applyPreset(name) {
    state.preset = name;
    var d = PRESETS[name] || PRESETS.threequarter;
    var dir = new THREE.Vector3(d[0], d[1], d[2]).normalize();
    var dist = 5.2 * Math.max(1, 0.85 / viewAspect());
    sharedTarget.set(0, 1, 0);
    camera.up.set(0, 1, 0);
    camera.position.copy(sharedTarget).addScaledVector(dir, dist);
    camera.lookAt(sharedTarget);
    allControls.forEach(function (c) { c.update(); });
    $all('#camSeg button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.cam === name)); });
    dirty = true;
  }

  function makeControls(canvas) {
    var c = new THREE.OrbitControls(camera, canvas);
    c.target = sharedTarget;  // every pane's controls drive the same camera around the same target
    c.enableDamping = false;
    c.minDistance = 0.8;
    c.maxDistance = 16;
    c.zoomSpeed = 0.8;
    c.addEventListener('change', function () {
      dirty = true;
      $all('#camSeg button').forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
    });
    c.update();
    allControls.push(c);
    return c;
  }

  // ---------------------------------------------------------------------------
  // 3D view (one renderer per pane)
  // ---------------------------------------------------------------------------

  function makeArrow(len) {
    var g = new THREE.Group();
    var shaftLen = Math.max(0.05, len - 0.05);
    var shaftGeo = new THREE.CylinderGeometry(0.0045, 0.0045, shaftLen, 8);
    shaftGeo.translate(0, shaftLen / 2, 0);
    var shaft = new THREE.Mesh(shaftGeo, new THREE.MeshStandardMaterial({ color: 0x7a5230, roughness: 0.8 }));
    var tipGeo = new THREE.ConeGeometry(0.011, 0.05, 10);
    tipGeo.translate(0, len - 0.025, 0);
    var tip = new THREE.Mesh(tipGeo, new THREE.MeshStandardMaterial({ color: 0x8d9196, metalness: 0.4, roughness: 0.45 }));
    g.add(shaft, tip);
    var fletchMat = new THREE.MeshStandardMaterial({ color: 0xb3261e, roughness: 0.9, side: THREE.DoubleSide });
    for (var k = 0; k < 3; k++) {
      var fg = new THREE.BoxGeometry(0.014, 0.06, 0.0012);
      fg.translate(0.0045 + 0.007, 0.07, 0);
      var f = new THREE.Mesh(fg, fletchMat);
      f.rotation.y = k * (Math.PI * 2 / 3);
      g.add(f);
    }
    g.traverse(function (o) { if (o.isMesh) o.castShadow = true; });
    return g;
  }

  function View3D(container) {
    this.container = container;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'gl';
    container.insertBefore(this.canvas, container.firstChild);
    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.outputEncoding = THREE.sRGBEncoding;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    var scene = this.scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xe4ecf5, 0x4a463f, 0.85));
    var key = new THREE.DirectionalLight(0xffffff, 1.9);
    key.position.set(-3.2, 5.6, 2.8);
    key.target.position.set(0, 0.9, 0);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    var sc = key.shadow.camera;
    sc.left = -2.6; sc.right = 2.6; sc.top = 2.6; sc.bottom = -2.6; sc.near = 0.5; sc.far = 14;
    key.shadow.bias = -0.0004;
    key.shadow.normalBias = 0.02;
    scene.add(key, key.target);
    var fill = new THREE.DirectionalLight(0xc9d6ff, 0.35);
    fill.position.set(3, 2.5, -2);
    scene.add(fill);

    var ground = new THREE.Mesh(
      new THREE.CircleGeometry(3, 72),
      new THREE.MeshStandardMaterial({ color: 0x3b3a36, roughness: 1, metalness: 0 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    this.bodies = {};      // sex -> Promise<{root, mixer, clips}>
    this.body = null;      // currently shown body record
    this.action = null;
    this.clipStart = 0;
    this.prep = null;
    this.holders = {};     // prop name -> Object3D (matrixAutoUpdate false)
    this.arrowLen = 0;
    this.items = null;

    var sgeo = new THREE.BufferGeometry();
    sgeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
    this.string = new THREE.Line(sgeo, new THREE.LineBasicMaterial({ color: 0xf3ead2 }));
    this.string.frustumCulled = false;
    this.string.visible = false;
    scene.add(this.string);

    this.rock = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1, 1),
      new THREE.MeshStandardMaterial({ color: 0x6b6560, flatShading: true, roughness: 0.95 })
    );
    this.rock.castShadow = true;
    this.rock.receiveShadow = true;
    this.rock.visible = false;
    scene.add(this.rock);

    this.controls = makeControls(this.canvas);
    this.width = 0; this.height = 0;
  }

  View3D.prototype.resize = function () {
    var w = this.container.clientWidth, h = this.container.clientHeight;
    if (!w || !h || (w === this.width && h === this.height)) return;
    this.width = w; this.height = h;
    this.renderer.setSize(w, h, false);
  };

  View3D.prototype.ensureBody = function (sex) {
    var self = this;
    if (!this.bodies[sex]) {
      this.bodies[sex] = getBodyBuffer(sex).then(parseGLB).then(function (gltf) {
        var root = gltf.scene;
        root.traverse(function (o) {
          if (o.isMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            if (o.isSkinnedMesh) o.frustumCulled = false;
            var mats = Array.isArray(o.material) ? o.material : [o.material];
            mats.forEach(function (m) {
              if (m && 'metalness' in m && !m.metalnessMap) m.metalness = Math.min(m.metalness, 0.1);
            });
          }
        });
        var clips = {};
        (gltf.animations || []).forEach(function (c) { clips[c.name] = c; });
        return { sex: sex, root: root, mixer: new THREE.AnimationMixer(root), clips: clips };
      });
      this.bodies[sex].catch(function () { delete self.bodies[sex]; });
    }
    return this.bodies[sex];
  };

  View3D.prototype.showBody = function (rec) {
    if (this.body && this.body !== rec) this.scene.remove(this.body.root);
    if (this.action) { this.action.stop(); this.action = null; }
    this.body = rec;
    if (rec && rec.root.parent !== this.scene) this.scene.add(rec.root);
  };

  /** Hide everything but the ground (used while loading or when a clip is missing). */
  View3D.prototype.clear = function () {
    if (this.body) { this.scene.remove(this.body.root); }
    if (this.action) { this.action.stop(); this.action = null; }
    this.body = null;
    this.prep = null;
    var h = this.holders;
    Object.keys(h).forEach(function (k) { h[k].visible = false; });
    this.string.visible = false;
    this.rock.visible = false;
  };

  function findClip(clips, name) {
    if (clips[name]) return clips[name];
    var lower = name.toLowerCase();
    var keys = Object.keys(clips);
    for (var i = 0; i < keys.length; i++) if (keys[i].toLowerCase() === lower) return clips[keys[i]];
    for (var j = 0; j < keys.length; j++) {
      var k = keys[j].toLowerCase();
      if (k.slice(-lower.length - 1) === '|' + lower || k.slice(-lower.length - 1) === '_' + lower) return clips[keys[j]];
    }
    return null;
  }

  /** Start the named glTF clip and attach the props of the prepared clip JSON. Returns false if the clip is missing. */
  View3D.prototype.setClip = function (rec, name, prep, items) {
    this.showBody(rec);
    var clip = findClip(rec.clips, name);
    if (!clip) return false;
    rec.mixer.stopAllAction();
    var action = rec.mixer.clipAction(clip);
    action.setLoop(THREE.LoopRepeat, Infinity);
    action.enabled = true;
    action.setEffectiveWeight(1);
    action.play();
    this.action = action;
    var start = Infinity;
    clip.tracks.forEach(function (t) { if (t.times.length) start = Math.min(start, t.times[0]); });
    this.clipStart = isFinite(start) ? start : 0;
    this.clipSpan = clip.duration - this.clipStart;
    this.prep = prep;
    this.items = items;

    var self = this;
    Object.keys(this.holders).forEach(function (k) { self.holders[k].visible = false; });
    Object.keys(prep.tracks).forEach(function (pname) { self.ensureHolder(pname, prep); });
    this.string.visible = !!prep.string;
    if (prep.rock) {
      this.rock.position.copy(prep.rock.pos);
      this.rock.scale.copy(prep.rock.scale).multiplyScalar(prep.rock.radius);
      this.rock.visible = true;
    } else {
      this.rock.visible = false;
    }
    return true;
  };

  View3D.prototype.ensureHolder = function (pname, prep) {
    var h = this.holders[pname];
    if (pname === 'arrow') {
      if (h && Math.abs(this.arrowLen - prep.arrowLen) > 1e-6) {
        this.scene.remove(h);
        h = null;
      }
      if (!h) {
        h = new THREE.Object3D();
        h.add(makeArrow(prep.arrowLen));
        this.arrowLen = prep.arrowLen;
      }
    } else if (!h) {
      h = new THREE.Object3D();
      var tpl = this.items && this.items[pname];
      if (tpl) h.add(tpl.clone(true));
      else if (ITEM_PROPS.indexOf(pname) === -1) return; // unknown prop without a model: ignore
    }
    h.matrixAutoUpdate = false;
    if (h.parent !== this.scene) this.scene.add(h);
    this.holders[pname] = h;
  };

  /** Pose body and props at local clip time t (seconds from the clip's first frame). */
  View3D.prototype.apply = function (t) {
    if (!this.body || !this.action || !this.prep) return;
    var prep = this.prep;
    var span = Math.max(0, this.clipSpan - 1e-5);
    var tt = Math.min(Math.max(t, 0), span);
    this.action.time = this.clipStart + tt;
    this.body.mixer.update(0);

    var f = tt * prep.fps;
    var self = this;
    Object.keys(prep.tracks).forEach(function (pname) {
      var h = self.holders[pname];
      if (!h) return;
      var vis = sampleTrack(prep.tracks[pname], f, h.matrix);
      h.visible = vis;
      h.matrixWorldNeedsUpdate = true;
    });
    if (prep.string) {
      var ix = frameIndices(f, prep.string.n), i0 = ix[0] * 9, i1 = ix[1] * 9, a = ix[2];
      var pts = prep.string.pts;
      var attr = this.string.geometry.attributes.position;
      for (var k = 0; k < 9; k++) attr.array[k] = pts[i0 + k] + (pts[i1 + k] - pts[i0 + k]) * a;
      attr.needsUpdate = true;
    }
  };

  View3D.prototype.render = function () {
    this.resize();
    if (!this.width || !this.height) return;
    camera.aspect = this.width / this.height;
    camera.updateProjectionMatrix();
    this.renderer.render(this.scene, camera);
  };

  // ---------------------------------------------------------------------------
  // Panes
  // ---------------------------------------------------------------------------

  function Pane(key) {
    this.key = key;
    this.el = document.getElementById('pane-' + key);
    this.viewEl = $('[data-role=view]', this.el);
    this.msgEl = $('[data-role=msg]', this.el);
    this.factsEl = $('[data-role=facts]', this.el);
    this.sourceEl = $('[data-role=source]', this.el);
    this.subEl = $('[data-role=sub]', this.el);
    this.spriteCanvas = $('[data-role=sprite]', this.el);
    this.view = null;
    this.mode = key === 'current' ? 'sprite' : '3d';
    this.ready = false;
    this.t = 0;
    this.duration = 0;
    this.fps = 24;
    this.frames = 0;
    this.sprite = null;   // {img, info}
    this.visible = true;
  }

  Pane.prototype.setMessage = function (text) {
    if (text) {
      this.msgEl.textContent = '';
      var pill = document.createElement('span');
      pill.className = 'pill';
      pill.textContent = text;
      this.msgEl.appendChild(pill);
      this.msgEl.hidden = false;
    }
    else { this.msgEl.hidden = true; }
  };

  Pane.prototype.ensureView = function () {
    if (!this.view) {
      try {
        this.view = new View3D(this.viewEl);
      } catch (err) {
        console.error(err);
        this.view = null;
        throw new Error('WebGL is not available in this browser.');
      }
    }
    return this.view;
  };

  Pane.prototype.reset = function () {
    this.ready = false;
    this.t = 0;
    this.duration = 0;
    this.frames = 0;
    this.sprite = null;
    this.subEl.textContent = '';
    this.factsEl.textContent = '';
    this.sourceEl.textContent = '';
    if (this.view) this.view.clear();
    var showGL = this.mode === '3d';
    if (this.view) this.view.canvas.style.display = showGL ? '' : 'none';
    if (this.spriteCanvas) this.spriteCanvas.style.display = showGL ? 'none' : '';
    this.setMessage('Loading…');
  };

  Pane.prototype.drawSprite = function () {
    var c = this.spriteCanvas;
    var w = this.viewEl.clientWidth, h = this.viewEl.clientHeight;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var cw = Math.round(w * dpr), ch = Math.round(h * dpr);
    if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; }
    var ctx = c.getContext('2d');
    ctx.clearRect(0, 0, cw, ch);
    if (!this.sprite) return;
    var info = this.sprite.info, img = this.sprite.img;
    var W = info.cell[0], H = info.cell[1];
    var row = Math.max(0, info.dirs.indexOf(state.dir));
    var frame = Math.floor(this.t * info.fps + 1e-6) % info.frames;
    var s = Math.min(cw * 0.9 / W, ch * 0.9 / H);
    var dw = W * s, dh = H * s;
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, frame * W, row * H, W, H, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
  };

  Pane.prototype.draw = function () {
    if (!this.visible) return;
    if (this.mode === 'sprite') {
      this.drawSprite();
      return;
    }
    if (!this.view) return;
    if (this.ready) this.view.apply(this.t);
    this.view.render();
  };

  Pane.prototype.frameLabel = function () {
    if (!this.duration) return '';
    var f;
    if (this.mode === 'sprite') f = Math.floor(this.t * this.fps + 1e-6) % this.frames;
    else f = Math.min(this.frames - 1, Math.round(this.t * this.fps));
    return this.t.toFixed(2) + ' s / ' + this.duration.toFixed(2) + ' s · frame ' + (f + 1) + ' / ' + this.frames;
  };

  var panes = {};
  VERSIONS.forEach(function (k) { panes[k] = new Pane(k); });
  var paneList = VERSIONS.map(function (k) { return panes[k]; });

  // ---------------------------------------------------------------------------
  // Facts line
  // ---------------------------------------------------------------------------

  function countOf(v) {
    if (typeof v === 'number') return v;
    if (Array.isArray(v)) return v.length;
    if (v && typeof v === 'object') {
      if (typeof v.count === 'number') return v.count;
      if (typeof v.total === 'number') return v.total;
      if (typeof v.faults === 'number') return v.faults;
      var sum = 0, any = false;
      Object.keys(v).forEach(function (k) {
        var x = v[k];
        if (typeof x === 'number') { sum += x; any = true; }
        else if (Array.isArray(x)) { sum += x.length; any = true; }
      });
      return any ? sum : null;
    }
    return null;
  }

  function span(cls, text) {
    var s = document.createElement('span');
    if (cls) s.className = cls;
    s.textContent = text;
    return s;
  }

  function renderFacts(el, summary) {
    el.textContent = '';
    if (!summary || typeof summary !== 'object') {
      el.appendChild(span('', 'No audit summary for this clip.'));
      return;
    }
    var audit = countOf(summary.audit);
    var clip = countOf(summary.strict_over_noise);
    if (audit !== null) {
      el.appendChild(document.createTextNode('Joint-limit faults: '));
      el.appendChild(span(audit === 0 ? 'ok' : 'warn', String(audit)));
    }
    if (clip !== null) {
      if (audit !== null) el.appendChild(document.createTextNode(' · '));
      el.appendChild(document.createTextNode('Clipping frames (>1.3 cm): '));
      el.appendChild(span(clip === 0 ? 'ok' : 'warn', String(clip)));
    }
    var cm = summary.strict_cm;
    var depthText = '';
    if (typeof cm === 'number') {
      depthText = 'Deepest overlap: ' + cm.toFixed(1) + ' cm';
    } else if (cm && typeof cm === 'object') {
      var entries = Object.keys(cm).map(function (k) {
        var v = cm[k];
        if (v && typeof v === 'object' && !Array.isArray(v)) v = typeof v.max === 'number' ? v.max : (typeof v.cm === 'number' ? v.cm : NaN);
        if (Array.isArray(v)) v = Math.max.apply(null, v.filter(function (x) { return typeof x === 'number'; }));
        return [k.replace(/_/g, ' '), Number(v)];
      }).filter(function (e) { return isFinite(e[1]); });
      entries.sort(function (a, b) { return b[1] - a[1]; });
      if (entries.length) {
        depthText = 'Deepest overlap by part: ' + entries.slice(0, 4).map(function (e) {
          return e[0] + ' ' + e[1].toFixed(1) + ' cm';
        }).join(', ');
      }
    }
    if (audit === null && clip === null && !depthText) {
      el.appendChild(span('', 'No audit summary for this clip.'));
      return;
    }
    if (depthText) el.appendChild(span('depth', depthText));
    var kinds = summary.audit_kinds;
    if (kinds && typeof kinds === 'object' && audit) {
      var list = Object.keys(kinds).map(function (k) {
        var v = kinds[k];
        var n = Array.isArray(v) ? Number(v[0]) : Number(v);
        return [k.replace(/_/g, ' ').trim(), n];
      }).filter(function (e) { return isFinite(e[1]) && e[1] > 0; });
      list.sort(function (a, b) { return b[1] - a[1]; });
      if (list.length) {
        el.appendChild(span('depth', 'Fault types: ' + list.slice(0, 4).map(function (e) {
          return e[0] + ' (' + e[1] + ' frames)';
        }).join(', ')));
      }
    }
  }

  // ---------------------------------------------------------------------------
  // Loading a selection into the panes
  // ---------------------------------------------------------------------------

  var refreshToken = 0;

  function clipEntry(sex, key) {
    return index && index[sex] && index[sex].clips && index[sex].clips[key] || null;
  }

  function hasCurrent3D() {
    return !!clipEntry(state.sex, state.anim + '_current');
  }

  function loadSpritePane(pane, token) {
    var info = sprites && sprites[state.sex] && sprites[state.sex][state.anim];
    $('[data-role=dirSeg]', pane.el).hidden = false;
    if (!info) {
      pane.setMessage('No sprite sheet for this animation.');
      pane.factsEl.textContent = '';
      return Promise.resolve();
    }
    pane.factsEl.textContent = (hasCurrent3D() ? 'Game sprite sheet, ' : 'The body .glb files have no clip for this one, so this is the game sprite sheet, ') + info.frames + ' frames';
    pane.sourceEl.textContent = info.fps + ' fps · facing ' + state.dir + ' · ' + info.cell[0] + ' x ' + info.cell[1] + ' px cells';
    return getImage(info.png).then(function (img) {
      if (token !== refreshToken) return;
      pane.sprite = { img: img, info: info };
      pane.fps = info.fps;
      pane.frames = info.frames;
      pane.duration = info.frames / info.fps;
      pane.subEl.textContent = info.frames + ' frames · ' + info.fps + ' fps';
      pane.ready = true;
      pane.setMessage('');
      dirty = true;
    }, function (err) {
      if (token !== refreshToken) return;
      pane.setMessage('Sprite sheet did not load: ' + err.message);
    });
  }

  function load3DPane(pane, clipKey, token) {
    if (pane.key === 'current') $('[data-role=dirSeg]', pane.el).hidden = true;
    var entry = clipEntry(state.sex, clipKey);
    if (!entry) {
      if (pane.view) pane.view.clear();
      pane.setMessage(index ? 'Not built yet.' : 'Not built yet (no index.json).');
      pane.factsEl.textContent = '';
      dirty = true;
      return Promise.resolve();
    }
    var view;
    try { view = pane.ensureView(); } catch (e) { pane.setMessage(e.message); return Promise.resolve(); }
    view.canvas.style.display = '';
    if (pane.spriteCanvas) pane.spriteCanvas.style.display = 'none';
    renderFacts(pane.factsEl, entry.summary);
    if (entry.source) pane.sourceEl.textContent = 'Source: ' + entry.source;
    var sex = state.sex;
    var jsonFile = entry.json || (sex + '_' + clipKey + '.json');
    return Promise.all([view.ensureBody(sex), getItems(), getClip(jsonFile)]).then(function (res) {
      if (token !== refreshToken) return;
      var rec = res[0], items = res[1], clip = res[2];
      var prep = clip.prep;
      if (entry.fps) prep.fps = entry.fps;
      if (entry.frames) prep.frames = entry.frames;
      if (!view.setClip(rec, clipKey, prep, items)) {
        view.clear();
        pane.setMessage('Not built yet (no "' + clipKey + '" animation in the body file).');
        dirty = true;
        return;
      }
      if (!entry.summary && clip.json.summary) renderFacts(pane.factsEl, clip.json.summary);
      if (clip.json.source) pane.sourceEl.textContent = 'Source: ' + clip.json.source;
      pane.fps = prep.fps;
      pane.frames = prep.frames || Math.round(view.clipSpan * prep.fps) + 1;
      var dur = (pane.frames - 1) / pane.fps;
      if (!(dur > 0)) dur = view.clipSpan;
      pane.duration = Math.max(dur, 1 / pane.fps);
      view.clipSpan = Math.min(view.clipSpan > 0 ? view.clipSpan : pane.duration, pane.duration + 1e-4);
      pane.subEl.textContent = pane.frames + ' frames · ' + pane.fps + ' fps';
      pane.ready = true;
      pane.setMessage('');
      dirty = true;
    }).catch(function (err) {
      if (token !== refreshToken) return;
      console.error(err);
      pane.setMessage('Could not load: ' + (err && err.message ? err.message : err));
      dirty = true;
    });
  }

  function refresh() {
    var token = ++refreshToken;
    paneList.forEach(function (p) { p.reset(); });

    var cur = panes.current;
    var modeSeg = $('[data-role=modeSeg]', cur.el);
    var has3D = hasCurrent3D();
    modeSeg.hidden = !has3D;
    state.currentMode = has3D ? state.currentPref : 'sprite';
    cur.mode = state.currentMode;
    $all('button', modeSeg).forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.mode === cur.mode)); });
    if (cur.view) cur.view.canvas.style.display = cur.mode === '3d' ? '' : 'none';
    cur.spriteCanvas.style.display = cur.mode === 'sprite' ? '' : 'none';

    var jobs = [];
    jobs.push(cur.mode === 'sprite' ? loadSpritePane(cur, token) : load3DPane(cur, state.anim + '_current', token));
    jobs.push(load3DPane(panes.scratch, state.anim + '_scratch', token));
    jobs.push(load3DPane(panes.lib, state.anim + '_lib', token));
    Promise.all(jobs).then(function () {
      if (token !== refreshToken) return;
      paneList.forEach(function (p) { p.t = 0; });
      updateScrubUI();
      dirty = true;
    });
    updateScrubUI();
    dirty = true;
  }

  // ---------------------------------------------------------------------------
  // Playback, scrub and the render loop
  // ---------------------------------------------------------------------------

  var scrubEl = $('#scrub');
  var readoutEl = $('#readout');
  var playBtn = $('#playBtn');

  function refPane() {
    if (panes.scratch.ready) return panes.scratch;
    if (panes.lib.ready) return panes.lib;
    if (panes.current.ready) return panes.current;
    return null;
  }

  function updateScrubUI() {
    var p = refPane();
    if (!p || !p.duration) {
      scrubEl.value = '0';
      readoutEl.textContent = '0.00 s';
      return;
    }
    scrubEl.value = String(Math.round(p.t / p.duration * 1000));
    readoutEl.textContent = p.frameLabel();
  }

  function setPlaying(on) {
    state.playing = on;
    playBtn.textContent = on ? 'Pause' : 'Play';
    playBtn.setAttribute('aria-label', on ? 'Pause' : 'Play');
    dirty = true;
  }

  function scrubTo(frac) {
    frac = Math.min(Math.max(frac, 0), 1);
    paneList.forEach(function (p) {
      if (!p.duration) return;
      var t = frac * p.duration;
      if (p.mode === 'sprite') t = Math.min(t, p.duration - 1e-4);
      p.t = t;
    });
    updateScrubUI();
    dirty = true;
  }

  function stepFrames(n) {
    setPlaying(false);
    paneList.forEach(function (p) {
      if (!p.duration || !p.frames) return;
      var f = p.mode === 'sprite' ? Math.floor(p.t * p.fps + 1e-6) : Math.round(p.t * p.fps);
      f = (((f + n) % p.frames) + p.frames) % p.frames;
      p.t = f / p.fps;
      if (p.mode !== 'sprite') p.t = Math.min(p.t, p.duration);
    });
    updateScrubUI();
    dirty = true;
  }

  var last = performance.now();
  var uiTick = 0;
  function tick(now) {
    requestAnimationFrame(tick);
    var dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    last = now;
    if (state.playing) {
      paneList.forEach(function (p) {
        if (!p.ready || !p.duration) return;
        // A 3D clip of N frames spans (N-1)/fps; wrapping straight from the last frame to the
        // first keeps body and props on the exact same clock.
        p.t = (p.t + dt * state.speed) % p.duration;
      });
      dirty = true;
      if (++uiTick % 2 === 0) updateScrubUI();
    }
    if (!dirty) return;
    dirty = false;
    paneList.forEach(function (p) {
      try { p.draw(); } catch (err) { console.error(err); }
    });
  }

  // ---------------------------------------------------------------------------
  // UI wiring
  // ---------------------------------------------------------------------------

  function wireSeg(sel, attr, onPick) {
    $all(sel + ' button').forEach(function (b) {
      b.addEventListener('click', function () {
        $all(sel + ' button').forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
        onPick(b.dataset[attr]);
      });
    });
  }

  wireSeg('#animSeg', 'anim', function (v) { if (v !== state.anim) { state.anim = v; refresh(); } });
  wireSeg('#sexSeg', 'sex', function (v) { if (v !== state.sex) { state.sex = v; refresh(); } });
  $all('#camSeg button').forEach(function (b) {
    b.addEventListener('click', function () { applyPreset(b.dataset.cam); });
  });
  wireSeg('#pane-current [data-role=dirSeg]', 'dir', function (v) {
    state.dir = v;
    var info = panes.current.sprite && panes.current.sprite.info;
    if (info) panes.current.sourceEl.textContent = info.fps + ' fps · facing ' + state.dir + ' · ' + info.cell[0] + ' x ' + info.cell[1] + ' px cells';
    dirty = true;
  });
  wireSeg('#pane-current [data-role=modeSeg]', 'mode', function (v) {
    state.currentPref = v;
    if (v !== state.currentMode) { state.currentMode = v; refresh(); }
  });

  playBtn.addEventListener('click', function () { setPlaying(!state.playing); });
  $('#prevBtn').addEventListener('click', function () { stepFrames(-1); });
  $('#nextBtn').addEventListener('click', function () { stepFrames(1); });
  $('#speedSel').addEventListener('change', function (e) { state.speed = Number(e.target.value) || 1; });

  scrubEl.addEventListener('pointerdown', function () { if (state.playing) setPlaying(false); });
  scrubEl.addEventListener('input', function () {
    if (state.playing) setPlaying(false);
    scrubTo(Number(scrubEl.value) / 1000);
  });

  document.addEventListener('keydown', function (e) {
    var tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA' || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === ' ' && tag !== 'BUTTON') { e.preventDefault(); setPlaying(!state.playing); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); stepFrames(-1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); stepFrames(1); }
  });

  if (window.ResizeObserver) {
    var ro = new ResizeObserver(function () { dirty = true; });
    paneList.forEach(function (p) { ro.observe(p.viewEl); });
  }
  window.addEventListener('resize', function () { dirty = true; });

  if (window.IntersectionObserver) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        paneList.forEach(function (p) {
          if (p.viewEl === en.target) { p.visible = en.isIntersecting; if (p.visible) dirty = true; }
        });
      });
    });
    paneList.forEach(function (p) { io.observe(p.viewEl); });
  }

  // ---------------------------------------------------------------------------
  // Boot
  // ---------------------------------------------------------------------------

  function boot() {
    var idx = fetchJSON(DATA + 'index.json').catch(function (err) {
      console.warn(err);
      statusError = '3D data is not ready yet (index.json missing). Showing the current sprites only.';
      return null;
    });
    var spr = fetchJSON(DATA + 'sprites.json').catch(function (err) {
      console.warn(err);
      return null;
    });
    Promise.all([idx, spr]).then(function (res) {
      index = res[0];
      sprites = res[1];
      renderStatus();
      // Create the 3D views up front so the camera preset can frame them.
      [panes.scratch, panes.lib].forEach(function (p) {
        try { p.ensureView(); } catch (e) { p.setMessage(e.message); }
      });
      applyPreset(state.preset);
      refresh();
    });
    requestAnimationFrame(tick);
  }

  // Read-only handle for debugging from the console.
  window.__heroViewer = {
    state: state, panes: panes, camera: camera, scrubTo: scrubTo, applyPreset: applyPreset,
    get index() { return index; }
  };

  boot();
})();
