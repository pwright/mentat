#!/usr/bin/env python3

import glob
import json
import os
import pprint

import yaml

import new



#def new_site ( root ) :
  #keys = [ 'events',
           #'raw_events',
           #'name',
           #'ingress-host',
           #'root',
           #'routers',
           #'service_controller',
           #'listeners',
           #'connectors' ]
  #site = dict.fromkeys ( keys, None )         
  #site [ 'root' ]       = root
  #site [ 'raw_events' ] = []
  #site [ 'events' ]     = []
  #site [ 'routers' ]    = []
  #site [ 'listeners' ]  = []
  #site [ 'connectors' ] = []
  #return site



#def new_router ( ) :
  #keys = [ "pod_name",
           #"pod_path",
           #"ip" ]
  #return dict.fromkeys ( keys, None )



#def new_service_controller ( ) :
  #keys = [ "name",
           #"pod_path",
           #"pod_ip" ]
  #return dict.fromkeys ( keys, None )



def get_dirs ( root ) :
    return [
        dir for dir in os.listdir ( root )
        if os.path.isdir ( os.path.join (root, dir) )
    ]



def _first_existing(paths):
  for candidate in paths:
    if candidate and os.path.isfile(candidate):
      return candidate
  return None



def _first_glob(patterns):
  for pattern in patterns:
    matches = glob.glob(pattern)
    if matches:
      return matches[0]
  return None



def _extract_router_ips(pod_yaml_data):
  metadata = pod_yaml_data.get('metadata', {})
  annotations = metadata.get('annotations', {})
  network_status_str = annotations.get('k8s.v1.cni.cncf.io/network-status')
  if network_status_str:
    try:
      network_status = json.loads(network_status_str)
    except json.JSONDecodeError:
      network_status = []
    for item in network_status:
      ips = item.get('ips', [])
      if ips:
        return ips

  status_data = pod_yaml_data.get('status', {})
  pod_ip = status_data.get('podIP')
  if pod_ip:
    return [pod_ip]
  pod_ips = status_data.get('podIPs', [])
  if isinstance(pod_ips, list):
    collected = []
    for ip_entry in pod_ips:
      if isinstance(ip_entry, dict) and 'ip' in ip_entry:
        collected.append(ip_entry['ip'])
      elif isinstance(ip_entry, str):
        collected.append(ip_entry)
    if collected:
      return collected
  return []



def get_site_routers ( site_path ) :
  site_name = site_path.split('/')[-1]
  routers = []
  pods_path = os.path.join(site_path, "pods")
  resources_path = os.path.join(site_path, "resources")

  if os.path.isdir(pods_path):
    for pod in get_dirs(pods_path):
      if not pod.startswith("skupper-router"):
        continue
      pod_yaml_file = os.path.join(pods_path, pod, "pod.yaml")
      if not os.path.isfile(pod_yaml_file):
        continue
      with open(pod_yaml_file, 'r') as file:
        pod_yaml_data = yaml.safe_load(file)
      router = new.new_router(pod, site_name)
      router['pod_path'] = pod_yaml_file
      router['ip'] = _extract_router_ips(pod_yaml_data)
      routers.append(router)

  elif os.path.isdir(resources_path):
    for resource in os.listdir(resources_path):
      if not resource.startswith("Pod-skupper-router"):
        continue
      pod_yaml_file = os.path.join(resources_path, resource)
      with open(pod_yaml_file, 'r') as file:
        pod_yaml_data = yaml.safe_load(file)
      metadata = pod_yaml_data.get('metadata', {})
      router_name = metadata.get('name')
      if not router_name:
        router_name = resource.removeprefix("Pod-").removesuffix(".yaml")
      router = new.new_router(router_name, site_name)
      router['pod_path'] = pod_yaml_file
      router['ip'] = _extract_router_ips(pod_yaml_data)
      routers.append(router)

  return routers



def get_service_controller ( site_path, site_name ) :
  service_controller = new.new_service_controller()
  pods_path = os.path.join(site_path, "pods")
  resources_path = os.path.join(site_path, "resources")

  if os.path.isdir(pods_path):
    for sc_path in get_dirs(pods_path) :
      if not sc_path.startswith('skupper-service-controller') :
        continue
      pod_yaml_path = os.path.join(pods_path, sc_path, "pod.yaml")
      if not os.path.isfile(pod_yaml_path):
        continue
      with open (pod_yaml_path, 'r') as file:
        pod_yaml_data = yaml.safe_load ( file )
      status_data = pod_yaml_data.get('status', {})
      if 'podIP' in status_data :
        service_controller['pod_ip']   = status_data['podIP']
        service_controller['pod_path'] = pod_yaml_path
        service_controller['name']     = f"{sc_path} {site_name}"

  elif os.path.isdir(resources_path):
    pattern = os.path.join(resources_path, 'Pod-skupper-service-controller*.yaml')
    for pod_yaml_path in glob.glob(pattern):
      with open (pod_yaml_path, 'r') as file:
        pod_yaml_data = yaml.safe_load ( file )
      metadata = pod_yaml_data.get('metadata', {})
      sc_name = metadata.get('name')
      status_data = pod_yaml_data.get('status', {})
      pod_ip = status_data.get('podIP')
      if pod_ip:
        service_controller['pod_ip']   = pod_ip
        service_controller['pod_path'] = pod_yaml_path
        service_controller['name']     = f"{sc_name or 'skupper-service-controller'} {site_name}"
        break

  return service_controller



#def new_listener ( ) :
  #keys     = [ 'name', 'port', 'role' ]
  #listener = dict.fromkeys ( keys, None )
  #listener['role'] = 'normal'   # Assume this is the default
  #return listener
#
#
#
#def new_connector ( ) :  
  #keys     = [ 'host', 'name', 'port', 'role' ]
  #connector = dict.fromkeys ( keys, None )
  #connector['role'] = 'normal'   # Assume this is the default
  #return connector



def read_skupper_site_yaml ( site, file_name ) :
  if not file_name or not os.path.isfile(file_name):
    print ( f"read_skupper_site_yaml info: file not found for site {site['name']}" )
    return

  with open (file_name, 'r') as file:
    yaml_data = yaml.safe_load ( file )
    yaml_data_data = yaml_data.get('data', {})

    if 'ingress-host' in yaml_data_data:
      site['ingress-host'] = yaml_data_data['ingress-host']
    else :
      print ( f"read_skupper_site_yaml info: ingress-host not found in file {file_name}" )
      


def read_skupper_internal_yaml ( site, file_name ) :
  if not file_name or not os.path.isfile(file_name):
    print ( f"read_skupper_internal_yaml info: file not found for site {site['name']}" )
    return

  with open (file_name, 'r') as file:
    yaml_data = yaml.safe_load ( file )
    yaml_data_data = yaml_data.get('data', {})
    if 'skrouterd.json' not in yaml_data_data:
      print ( f"read_skupper_internal_yaml info: skrouterd.json not found in file {file_name}" )
      return

    router_json_str  = yaml_data_data['skrouterd.json']
    router_json_data = json.loads(router_json_str)
    for item in router_json_data :
      if len(item) < 2:
        continue
      entry_type, entry_data = item[0], item[1]
      if entry_type == 'listener' :
        listener = new.new_listener()
        listener.update ( { k: entry_data[k] for k in ['name', 'port', 'role'] if k in entry_data } )
        site['listeners'].append(listener)
      elif entry_type == 'connector' :
        connector = new.new_connector()
        connector.update ( { k: entry_data[k] for k in ['host', 'name', 'port', 'role'] if k in entry_data } )
        site['connectors'].append(connector)



def read_site ( network, path ) :
  site_name = path.split('/')[-1]
  site = new.new_site ( site_name, path )

  configmaps_dir = os.path.join(path, 'configmaps')
  resources_dir  = os.path.join(path, 'resources')

  # skupper-site.yaml ----------------------------------------
  site_file = _first_existing([
    os.path.join(configmaps_dir, 'skupper-site.yaml')
  ])
  if not site_file and os.path.isdir(resources_dir):
    site_file = _first_glob([
      os.path.join(resources_dir, 'Configmap-skupper-site*.yaml'),
      os.path.join(resources_dir, 'ConfigMap-skupper-site*.yaml')
    ])
  read_skupper_site_yaml ( site, site_file )

  # skupper-internal.yaml ----------------------------------------
  internal_file = _first_existing([
    os.path.join(configmaps_dir, 'skupper-internal.yaml')
  ])
  if not internal_file and os.path.isdir(resources_dir):
    internal_file = _first_glob([
      os.path.join(resources_dir, 'Configmap-skupper-internal*.yaml'),
      os.path.join(resources_dir, 'ConfigMap-skupper-internal*.yaml')
    ])
  read_skupper_internal_yaml ( site, internal_file )

  site['routers']            = get_site_routers ( path )
  site['service_controller'] = get_service_controller ( path, site['name'] )

  network['sites'].append(site)

      



def read_network ( network ) :
  root = network['root']
  for dir in sorted(os.listdir ( root )) :
    if dir == 'versions':
      continue
    site_path = os.path.join (root, dir)
    if not os.path.isdir ( site_path ):
      continue
    has_pods = os.path.isdir(os.path.join(site_path, 'pods'))
    has_resources = os.path.isdir(os.path.join(site_path, 'resources'))
    if not (has_pods or has_resources):
      continue
    read_site ( network, site_path )
