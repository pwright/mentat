#!/usr/bin/env python3

import sys
import os
import re
from   datetime import datetime, timezone
import pprint
import cmd

import new
import config
from CLI import MentatCLI




def get_dirs ( root ) :
  return [
    dir for dir in os.listdir ( root )
      if os.path.isdir ( os.path.join (root, dir) )
  ]



def read_router_log ( mentat, router, log_file_path, line_list, router_name_prefix ) :
  if router_name_prefix :
    router_name = router_name_prefix + ' ' + router['name']
  else :
    router_name = router['name']

  print ( f"mentat info: read_router_log: router: {router_name} file: {log_file_path}" )
  timestamp_regex = r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{6})'
  line_count = 0
  with open(log_file_path) as f:
    content = f.readlines()
    for line_str in content :
      line_str = line_str.rstrip()
      match = re.match ( timestamp_regex, line_str )
      if match :
        line_count += 1
        line = new.new_event ( 'log_line', match.group(1) )
        line['line']        = line_str
        line['file_path']   = log_file_path
        line['line_number'] = line_count
        line['router']      = router_name
        line['site']        = router['site']
        line_list.append ( line )
        # Also append this line to the grand top-level list
        mentat['events'].append ( line )
  print ( f"mentat info: read_router_log: read {line_count} lines" )



def print_router_events ( mentat ) :
  print ( "\n\n\n" )
  for site in mentat['sites'] :
    print ( "========================================================" )
    print (   site['name']  )
    print ( "========================================================" )
    for router in site['routers'] :
      print ( f"  router:  {router['name']}" )
  
      print ( "\n\nprevious events: " )
      for event in router['previous_events'] :
        pprint.pprint ( event )
  
      print ( "\n\ncurrent events: " )
      for event in router['current_events'] :
        pprint.pprint ( event )
  

  
def read_events ( mentat ) :
  site_names = get_dirs(mentat['root'])
  for site_name in site_names :
    site_root = f"{mentat['root']}/{site_name}"
    pods_path = os.path.join(site_root, 'pods')
    logs_root = os.path.join(site_root, 'logs')
    if not (os.path.isdir(pods_path) or os.path.isdir(logs_root)):
      continue
    print ( f"site_root == {site_root}" )
    site = next((s for s in mentat['sites'] if s['name'] == site_name), None)
    if site is None :
      site = new.new_site ( site_name, site_root )
      mentat['sites'].append(site)

    if site.get('routers') is None :
      site['routers'] = []
    router_by_name = {}
    for router in site['routers'] :
      router['current_events']  = []
      router['previous_events'] = []
      router_by_name[router['name']] = router

    if os.path.isdir(pods_path):
      pod_names = get_dirs(pods_path)
      for pod_name in pod_names :
        if not pod_name.startswith('skupper-router') :
          continue
        router = router_by_name.get(pod_name)
        if router is None :
          router = new.new_router ( pod_name, site_name )
          site['routers'].append ( router )
          router_by_name[pod_name] = router
        logs_path = os.path.join(pods_path, pod_name, 'logs')
        if not os.path.isdir(logs_path):
          continue
        for basename in os.listdir(logs_path) :
          if not basename.startswith ( 'router-logs' ) :
            continue
          file_name = os.path.join(logs_path, basename)
          if basename == 'router-logs-previous.txt' :
            print ( f"mentat info: main: reading previous events for router {router['name']}" )
            read_router_log ( mentat, router, file_name, router['previous_events'], 'previous' )  
          elif basename == 'router-logs.txt' :
            print ( f"mentat info: main: reading latest events for router {router['name']}" )
            read_router_log ( mentat, router, file_name, router['current_events'], None )  
    elif os.path.isdir(logs_root):
      router_files = {}
      for basename in os.listdir(logs_root):
        if not basename.startswith('skupper-router'):
          continue
        if not basename.endswith('.txt'):
          continue
        stem = basename[:-4]
        if stem.endswith('-router-previous'):
          router_name = stem[:-len('-router-previous')]
          router_files.setdefault(router_name, {})['previous'] = os.path.join(logs_root, basename)
        elif stem.endswith('-router'):
          router_name = stem[:-len('-router')]
          router_files.setdefault(router_name, {})['current'] = os.path.join(logs_root, basename)
      for router_name, files in router_files.items():
        router = router_by_name.get(router_name)
        if router is None :
          router = new.new_router ( router_name, site_name )
          site['routers'].append ( router )
          router_by_name[router_name] = router
        if 'previous' in files :
          print ( f"mentat info: main: reading previous events for router {router['name']}" )
          read_router_log ( mentat, router, files['previous'], router['previous_events'], 'previous' )
        if 'current' in files :
          print ( f"mentat info: main: reading latest events for router {router['name']}" )
          read_router_log ( mentat, router, files['current'], router['current_events'], None )

  # Sort the unified list in chronological order
  print ( f"mentat info: sorting events" )
  sorted_events = sorted(mentat['events'], key=lambda x: x['micros'])
  mentat['events'] = sorted_events

  # And assign IDs to them all
  id = 1
  for event in mentat['events'] :
    event['id'] = id
    id += 1
  

    
#================================================================
#  Main
#================================================================

def main ( ) :
  root   =  sys.argv[1]
  mentat = new.new_mentat ( root )

  config.read_network ( mentat )
  read_events ( mentat )
  print ( f"mentat now has {len(mentat['events'])} total events" )
  #print_router_events ( mentat )

  cli = MentatCLI(mentat)

  try:
    cli.cmdloop()
  except KeyboardInterrupt:
    print("\nInterrupted. Exiting...")
  except EOFError:
    print("\nGoodbye!")



if __name__ == '__main__':
  main()



