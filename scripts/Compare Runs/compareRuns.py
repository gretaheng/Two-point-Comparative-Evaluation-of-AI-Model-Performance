import csv, re, argparse
from enum import Enum

class Sources(Enum):
	author = "author"
	subject = "subject"

	def __str__(self):
		return self.value

def processValues(row,header,storage):
	value_list = re.split('\n|; ',row[header])
	if value_list[0] != '':
		storage[header] = []
		for value_string in value_list:
			if value_string != '':
				storage[header].append({'value': value_string.rstrip('.')})
	else:
		storage[header] = ''

def addLinks(row,header,storage):
	link_list = re.split('\n|; ',row[header])
	if link_list[0] != '':
		for i in range(0,len(link_list)):
			if i < len(storage):
				storage[i]['uri'] = link_list[i]

def findDiff(first,second,heading,datatype):
	if heading in first and first[heading] != '' and second[heading] != '':
		first_values = set([x[datatype] for x in first[heading] if datatype in x])
		second_values = set([x[datatype] for x in second[heading] if datatype in x])
		return [list(first_values.intersection(second_values)),list(first_values - second_values),list(second_values - first_values)]
	elif heading in first and first[heading] != '':
		return [[],[x[datatype] for x in first[heading] if datatype in x],[]]
	elif second[heading] != '':
		return [[],[],[x[datatype] for x in second[heading] if datatype in x]]
	else:
		return [[],[],[]]

def runDiff(first,second):
	header_row = ['AI Model','Type of Resource','Prompt','LCSH in Both Runs','LCSH in Run 1','LCSH in Run 2','LCSH URI in Both Runs','LCSH URI in Run 1','LCSH URI in Run 2','FAST in Both Runs','FAST in Run 1','FAST in Run 2','FAST URI in Both Runs','FAST URI in Run 1','FAST URI in Run 2','LCGFT in Both Runs','LCGFT in Run 1','LCGFT in Run 2','LCGFT URI in Both Runs','LCGFT URI in Run 1','LCGFT URI in Run 2','Keywords in Both Runs','Keywords in Run 1','Keywords in Run 2']
	with open('subject_difference.csv','w') as outfile:
		outwriter = csv.writer(outfile,delimiter=',')
		outwriter.writerow(header_row)
		for m in first:
			for rt in first[m]:
				for p in first[m][rt]:
					output_row = [m,rt,p]
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'LCSH','value')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'LCSH','uri')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'FAST','value')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'FAST','uri')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'LCGFT','value')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'LCGFT','uri')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'Keywords','value')
					outwriter.writerow(output_row)

def findAuthorDiff(first,second):
	header_row = ['AI Model','Type of Resource','Prompt','Author in Both Runs','Author in Run 1','Author in Run 2','Author URI in Both Runs','Author URI in Run 1','Author URI in Run 2']
	with open('author_difference.csv','w') as outfile:
		outwriter = csv.writer(outfile,delimiter=',')
		outwriter.writerow(header_row)
		for m in first:
			for rt in first[m]:
				for p in first[m][rt]:
					output_row = [m,rt,p]
					print(first[m][rt][p])
					print(second[m][rt][p])
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'Author','value')
					output_row += findDiff(first[m][rt][p],second[m][rt][p],'Author','uri')
					outwriter.writerow(output_row)

def compareRuns(args):
	first_results = {}
	second_results = {}

	if args.mode == Sources.subject:
		with open('first_run.csv','r') as first_file:
			first_reader = csv.DictReader(first_file,delimiter=',')
			for row in first_reader:
				if 'ChatGPT' in row['model']:
					model = 'ChatGPT'
				else:
					model = row['model']

				if model not in first_results:
					first_results[model] = {}

				record_type = row['record type']

				if record_type not in first_results[model]:
					first_results[model][record_type] = {}

				prompt = row['prompt']
				first_results[model][record_type][prompt] = {}
				subdivisions = row['subject headings cleaned'].split('||')
				for subdivision in subdivisions:
					split_index = subdivision.find(':')
					heading = subdivision[:split_index]
					first_results[model][record_type][prompt][heading] = []
					values = subdivision[split_index+2:]
					values_list = values.split('; ')
					for value in values_list:
						if 'http' in value:
							print(model,record_type,prompt)
							print(value)
							division_index = value.rfind(', http')
							print(division_index)
							text_value = value[:division_index]
							uri_value = value[division_index+2:]
							first_results[model][record_type][prompt][heading].append({'value': text_value.rstrip('.'), 'uri': uri_value})
						else:
							first_results[model][record_type][prompt][heading].append({'value': value.rstrip('.')})

		print(first_results)

		with open('second_run.csv','r') as second_file:
			second_reader = csv.DictReader(second_file,delimiter=',')
			for r in second_reader:
				if 'ChatGPT' in r['model']:
					model = 'ChatGPT'
				else:
					model = r['model']

				if model not in second_results:
					second_results[model] = {}

				record_type = r['record type']

				if record_type not in second_results[model]:
					second_results[model][record_type] = {}

				prompt = r['prompt']
				second_results[model][record_type][prompt] = {}
				processValues(r,'LCSH',second_results[model][record_type][prompt])
				if r['LCSH URI']:
					addLinks(r,'LCSH URI',second_results[model][record_type][prompt]['LCSH'])

				processValues(r,'FAST',second_results[model][record_type][prompt])
				if r['FAST URI']:
					addLinks(r,'FAST URI',second_results[model][record_type][prompt]['FAST'])

				processValues(r,'LCGFT',second_results[model][record_type][prompt])
				if r['LCGFT URI']:
					addLinks(r,'LCGFT URI',second_results[model][record_type][prompt]['LCGFT'])

				processValues(r,'Keywords',second_results[model][record_type][prompt])
		
		runDiff(first_results,second_results)
	else:
		with open('first_author.csv','r') as first_file:
			first_reader = csv.DictReader(first_file,delimiter=',')
			for row in first_reader:
				if 'ChatGPT' in row['model']:
					model = 'ChatGPT'
				else:
					model = row['model']

				if model not in first_results:
					first_results[model] = {}

				record_type = row['record type']

				if record_type not in first_results[model]:
					first_results[model][record_type] = {}

				prompt = row['prompt']
				first_results[model][record_type][prompt] = {}
				processValues(row,'author [heading]',first_results[model][record_type][prompt])
				if 'author URI' in row:
					addLinks(row,'author URI',first_results[model][record_type][prompt]['author [heading]'])

				first_results[model][record_type][prompt]['Author'] = first_results[model][record_type][prompt]['author [heading]']


		with open('second_author.csv','r') as second_file:
			second_reader = csv.DictReader(second_file,delimiter=',')
			for r in second_reader:
				print(r)
				if 'ChatGPT' in r['model']:
					model = 'ChatGPT'
				else:
					model = r['model']

				if model not in second_results:
					second_results[model] = {}

				record_type = r['record type']

				if record_type not in second_results[model]:
					second_results[model][record_type] = {}

				prompt = r['prompt']
				second_results[model][record_type][prompt] = {}
				processValues(r,'author',second_results[model][record_type][prompt])
				if 'author URI' in row:
					addLinks(r,'author URI',second_results[model][record_type][prompt]['author'])

				second_results[model][record_type][prompt]['Author'] = second_results[model][record_type][prompt]['author']

		findAuthorDiff(first_results,second_results)

if __name__ == '__main__':
	parser = argparse.ArgumentParser()
	parser.add_argument("mode", type=Sources, choices=list(Sources), help="Target record to check")
	args = parser.parse_args()

	compareRuns(args)