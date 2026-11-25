import * as THREE from 'three';
import { OrbitControls } from './vendor/three/OrbitControls.js';

const geometryCache = new Map();
const bundleCache = new Map();
async function geometryFor(url) {
  const [resource, member] = url.split('#');
  if (member) {
    if (!bundleCache.has(resource)) bundleCache.set(resource, fetch(resource).then(response => {
      if (!response.ok) throw new Error(`无法载入建筑模型 (${response.status})`);
      return response.json();
    }).catch(error => { bundleCache.delete(resource); throw error; }));
    const data = (await bundleCache.get(resource))[member];
    if (!data) throw new Error(`建筑构件不存在：${member}`);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(data.positions, 3));
    geometry.setIndex(data.indices);
    geometry.computeVertexNormals();
    return geometry;
  }
  if (!geometryCache.has(url)) geometryCache.set(url, fetch(url).then(response => {
    if (!response.ok) throw new Error(`无法载入模型 (${response.status})`);
    return response.json();
  }).catch(error => { geometryCache.delete(url); throw error; }));
  const data = await geometryCache.get(url);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(data.positions, 3));
  geometry.setIndex(data.indices);
  geometry.computeVertexNormals();
  return geometry;
}

export class ModelViewer {
  constructor(element, onSelect) {
    this.element = element;
    this.onSelect = onSelect;
    this.sequence = 0;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#edf1e9');
    this.camera = new THREE.PerspectiveCamera(34, 1, .05, 10000);
    this.camera.up.set(0, 0, 1);
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    element.append(this.renderer.domElement);
    this.renderer.domElement.setAttribute('aria-hidden', 'true');
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = .12;
    this.controls.enablePan = true;
    this.controls.maxPolarAngle = Math.PI * .94;
    this.controls.minDistance = 1;
    this.controls.maxDistance = 5000;
    this.scene.add(new THREE.HemisphereLight('#fffff5', '#c4d0b9', 2.6));
    const light = new THREE.DirectionalLight('#fff6e6', 3.1);
    light.position.set(-160, -240, 340);
    light.castShadow = true;
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.camera.left = light.shadow.camera.bottom = -500;
    light.shadow.camera.right = light.shadow.camera.top = 500;
    light.shadow.camera.near = 1;
    light.shadow.camera.far = 1500;
    light.shadow.normalBias = .3;
    this.scene.add(light);
    const fill = new THREE.DirectionalLight('#e4f0ea', .7);
    fill.position.set(120, 140, 180);
    this.scene.add(fill);
    this.model = new THREE.Group();
    this.scene.add(this.model);
    this.ground = new THREE.Mesh(new THREE.PlaneGeometry(1000, 1000), new THREE.ShadowMaterial({ opacity: .11 }));
    this.ground.receiveShadow = true;
    this.ground.position.z = -.15;
    this.scene.add(this.ground);
    this.grid = new THREE.GridHelper(600, 60, '#dbe3d5', '#e2e8db');
    this.grid.rotation.x = Math.PI / 2;
    this.grid.position.z = -.3;
    this.grid.material.transparent = true;
    this.grid.material.opacity = .45;
    this.scene.add(this.grid);
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(element);
    this.renderer.domElement.addEventListener('pointerdown', event => { this.pointerStart = [event.clientX, event.clientY]; });
    this.renderer.domElement.addEventListener('pointerup', event => {
      if (!this.pointerStart || Math.hypot(event.clientX - this.pointerStart[0], event.clientY - this.pointerStart[1]) > 5) return;
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1);
      this.raycaster.setFromCamera(this.pointer, this.camera);
      const hit = this.raycaster.intersectObjects(this.meshes || [], false).find(hit => hit.object.visible && !(hit.object.material.clippingPlanes || []).some(plane => plane.distanceToPoint(hit.point) < 0));
      if (hit && this.assembly) this.onSelect(hit.object.userData.id);
    });
    this.renderer.setAnimationLoop(() => {
      if (document.hidden || !this.element.getBoundingClientRect().width) return;
      this.controls.update();
      this.ground.visible = this.grid.visible = this.camera.position.z > this.ground.position.z;
      this.renderer.render(this.scene, this.camera);
    });
    this.resize();
  }
  resize() {
    const width = this.element.clientWidth, height = this.element.clientHeight;
    if (!width || !height) return;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
  }
  clear() {
    this.model.traverse(object => {
      if (object.geometry) object.geometry.dispose();
      if (object.material) object.material.dispose();
    });
    this.model.clear();
    this.meshes = [];
    this.selected = null;
  }
  async load(item, assembly = false) {
    const sequence = ++this.sequence;
    this.clear();
    this.assembly = assembly;
    this.helpersVisible = false;
    const instances = assembly ? item.instances : [{ id: item.id, part: item.id, mesh: item.mesh, explodeOffset: [0, 0, 0] }];
    const geometries = await Promise.all(instances.map(instance => geometryFor(instance.mesh)));
    if (sequence !== this.sequence) { geometries.forEach(geometry => geometry.dispose()); return; }
    instances.forEach((instance, index) => {
      const helper = instance.objectRole === 'relationship_proxy';
      const baseColor = helper ? '#6489b6' : assembly && instance.assetClass === '专用模型' ? '#8ca99c' : '#bd925c';
      const material = new THREE.MeshStandardMaterial({ color: baseColor, roughness: .83, metalness: 0, flatShading: true, transparent: helper, opacity: helper ? .32 : 1, depthWrite: !helper });
      const mesh = new THREE.Mesh(geometries[index], material);
      mesh.visible = !helper;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.userData = { ...instance, baseColor };
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geometries[index], 20), new THREE.LineBasicMaterial({ color: '#594c36', transparent: true, opacity: .28 }));
      edges.raycast = () => {};
      mesh.add(edges);
      this.model.add(mesh);
      this.meshes.push(mesh);
    });
    this.setView('iso');
  }
  fit(direction = null) {
    if (!this.meshes.length) return;
    const box = new THREE.Box3();
    // Frame the whole assembly, including hidden parts, for a stable inspection view.
    for (const mesh of this.meshes) box.expandByObject(mesh);
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const viewDirection = direction || this.camera.position.clone().sub(this.controls.target).normalize();
    const limitingFov = Math.min(THREE.MathUtils.degToRad(this.camera.fov), 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2) * this.camera.aspect));
    const distance = sphere.radius / Math.sin(limitingFov / 2) * 1.13;
    this.controls.target.copy(sphere.center);
    this.camera.position.copy(sphere.center).add(viewDirection.multiplyScalar(distance));
    this.camera.near = Math.max(.01, distance / 1000);
    this.camera.far = distance * 30;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.ground.position.z = box.min.z - .1;
    this.grid.position.z = box.min.z - .2;
  }
  setView(view) {
    const directions = { iso: [1.25, -1.8, 1.2], front: [0, -1, .0001], side: [1, 0, .0001], top: [.0001, 0, 1] };
    this.fit(new THREE.Vector3(...directions[view]).normalize());
  }
  explode(value) {
    for (const mesh of this.meshes) mesh.position.fromArray(mesh.userData.explodeOffset).multiplyScalar(value);
    this.fit();
  }
  select(id) {
    this.selected = id;
    for (const mesh of this.meshes) {
      mesh.material.color.set(mesh.userData.id === id ? '#d3a95d' : mesh.userData.baseColor);
      mesh.material.emissive.set(mesh.userData.id === id ? '#57401b' : '#000000');
      mesh.material.emissiveIntensity = .12;
    }
  }
  setVisible(id, visible) {
    const mesh = this.meshes.find(mesh => mesh.userData.id === id);
    if (mesh) mesh.visible = visible;
  }
  setHelpersVisible(visible) { this.helpersVisible = visible; for (const mesh of this.meshes) if (mesh.userData.objectRole === 'relationship_proxy') mesh.visible = visible; }
  showAll() { for (const mesh of this.meshes) mesh.visible = mesh.userData.objectRole !== 'relationship_proxy' || this.helpersVisible; }
  isVisible(id) { return this.meshes.find(mesh => mesh.userData.id === id)?.visible ?? true; }
}
