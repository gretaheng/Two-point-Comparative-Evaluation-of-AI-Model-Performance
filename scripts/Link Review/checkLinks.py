import argparse, csv, re, requests
from enum import Enum
from lxml import etree

class Sources(Enum):
	author = "author"
	subject = "subject"

	def __str__(self):
		return self.value

#Porcess CSV with AI generated links for authors that need to be checked, 
#plus subject headings and links for those headings that also need to be checked
def checkLinks(args):
	output = []
	with open(args.input,'r') as infile:
		datareader = csv.DictReader(infile,delimiter=',')
		if args.mode == Sources.author:
			parser = etree.XMLParser(recover=True)
			header_row = ['AI Model','Type of Resource','Prompt','author','author URI','result','name from URI']
			for row in datareader:
				urls = re.findall(r"https?:\/\/viaf\.org\/[a-z0-9\/]*\/?",row['author URI'])
				if len(urls) > 0:
					for url in urls:
						if url[-1:] == '/':
							url = url[:-1]
						
						viaf_id = url[url.rfind('/')+1:]
#						print(f"URL: {url}")
#						print(viaf_id)
						result = requests.post('https://viaf.org/api/cluster-record',json={"reqValues":{"recordId":str(viaf_id),"idSourceId":False,"acceptFiletype":"rdf+xml"},"meta":{"env":"prod","pageIndex":0,"pageSize":1}})

						if result.status_code == 200:
							tree = etree.fromstring(result.content.decode('utf-8'),parser=parser)
							prefLabel = tree.xpath('//rdf:Description[skos:inScheme/@rdf:resource = "http://viaf.org/authorityScheme/LC"]/skos:prefLabel/text()', namespaces={'skos': 'http://www.w3.org/2004/02/skos/core#', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'})
							if len(prefLabel) == 0:
								prefLabel = tree.xpath('//rdf:Description[skos:inScheme/@rdf:resource = "http://viaf.org/authorityScheme/ISNI"]/skos:prefLabel/text()', namespaces={'skos': 'http://www.w3.org/2004/02/skos/core#', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'})

							if len(prefLabel) == 0:
								prefLabel = tree.xpath('//rdf:Description[skos:inScheme/@rdf:resource]/skos:prefLabel/text()', namespaces={'skos': 'http://www.w3.org/2004/02/skos/core#', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'})

							if len(prefLabel) > 0:
								if row['author'] in result.content.decode('utf-8'):
									output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],row['author'],url,"Valid URL",prefLabel[0]])
								else:
									output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],row['author'],url,"Valid URL, expected author not present",prefLabel[0]])
							else:
								output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],row['author'],url,"Valid URL, expected author not present","LABEL NOT FOUND"])
						else:
							output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],row['author'],url,"Invalid URL","N/A"])
#						print(result.status_code)
#						print(result.content)
						#check to see if url resloves, and if it matches the name
#						print(row['author'],urls)
				else:
					output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],"N/A","N/A","N/A","N/A"])
		else:
			header_row = ['AI Model','Type of Resource','Prompt','subject','subject URI','result','heading from URI']
			for row in datareader:
				if row['subject headings']:
					pairs = row['subject headings'].split('\n')
					for pair in pairs:
						components = pair.split(': ')
						print(components[0])
						print(components[1])
						if 'subjects' in components[1] or 'genreForms' in components[1]:
							result = requests.get(f'{components[1]}.madsrdf.rdf')
							if result.status_code == 200:
								tree = etree.fromstring(result.content)
								authoritativeLabel = tree.xpath('//madsrdf:authoritativeLabel/text()', namespaces={"rdf": 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', 'madsrdf': 'http://www.loc.gov/mads/rdf/v1#'})
								print(authoritativeLabel)
								if components[0] in authoritativeLabel or components[0][:-1] in authoritativeLabel:
									output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Valid URL",authoritativeLabel[0]])
								else:
									if len(authoritativeLabel) > 0:
										output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Valid URL, expected subject not present",authoritativeLabel[0]])
									else:
										output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Valid URL, expected subject not present","LABEL NOT FOUND"])
							else:
								output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Invalid URL","N/A"])
						else:
							result = requests.get(f'{components[1]}.rdf.xml')
							if result.status_code == 200:
								tree = etree.fromstring(result.content)
								prefLabel = tree.xpath('//skos:prefLabel/text()', namespaces={'skos': 'http://www.w3.org/2004/02/skos/core#'})
								if components[0] in prefLabel or components[0][:-1] in prefLabel:
									output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Valid URL",prefLabel[0]])
								else:
									output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Valid URL, expected subject not present",prefLabel[0]])
							else:
								output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],components[0],components[1],"Invalid URL","N/A"])
				else:
					output.append([row['AI Model'],row['Type of Resource'],row['Prompt'],"N/A","N/A","N/A","N/A"])

	with open(args.output,'w') as outfile:
		outwriter = csv.writer(outfile,delimiter=',')
		outwriter.writerow(header_row)
		for r in output:
			outwriter.writerow(r)

if __name__ == '__main__':
	parser = argparse.ArgumentParser()
	parser.add_argument("input", help="CSV file to process")
	parser.add_argument("output", help="CSV output file")
	parser.add_argument("mode", type=Sources, choices=list(Sources), help="Target record to check")
	args = parser.parse_args()

	checkLinks(args)